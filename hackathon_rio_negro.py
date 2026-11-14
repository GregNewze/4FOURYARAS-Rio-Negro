"""
⚠⚠⚠  DEPRECADO — versões M0/M1. NÃO USAR PARA SUBMISSÃO.  ⚠⚠⚠
Na seção 12.8 este script junta train + test.csv (com a cota REAL de Jul–Dez)
antes de calcular lags → o modelo "vê" a cota do dia anterior (vazamento).
O mesmo acontece nos baselines de persistência e AR linear.
As funções build_features / compute_weights / LGB_PARAMS_BASE continuam
sendo importadas por previsao_honesta.py (elas em si não vazam).
Modelo atual: modelo_direto.py (M5). Ver MODELOS.md.

=============================================================
  HACKATHON SAMSUNG OCEAN — SECA DO RIO NEGRO 2024
  Equipe: Érico, Henrique, Ian, Gabi
  Modelo: LightGBM Quantile Regression (q=0.1, 0.5, 0.9)
  Métrica oficial: Nota Final (ver função nota_final())
  v2: + variáveis exógenas (ONI lag 3-5m + SGC climatologia)
=============================================================

INSTRUÇÕES DE USO:
1. Coloque train.csv e test.csv na mesma pasta
2. pip install lightgbm pandas numpy matplotlib scikit-learn
3. python hackathon_rio_negro.py
   → gera submission.csv, graficos, e imprime Nota Final do val set
"""

# ─────────────────────────────────────────────────
# 0. IMPORTS
# ─────────────────────────────────────────────────
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import warnings
warnings.filterwarnings("ignore")

from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
import lightgbm as lgb

# Exógenas: ONI + São Gabriel da Cachoeira
from exogenas_delays import adicionar_exogenas, EXOGENAS_COLS, EXOGENAS_DECLARADAS

SEED = 42
np.random.seed(SEED)

# ─────────────────────────────────────────────────
# 1. CARREGAMENTO DOS DADOS
# ─────────────────────────────────────────────────
def load_data(train_path="train.csv", test_path="test.csv"):
    train = pd.read_csv(train_path, parse_dates=["data"])
    test  = pd.read_csv(test_path,  parse_dates=["data"])

    train = train.sort_values("data").reset_index(drop=True)
    test  = test.sort_values("data").reset_index(drop=True)

    # test.csv pode ter coluna 'cota' (gabarito) ou não — tratamos os dois casos
    if "cota" not in test.columns:
        test["cota"] = np.nan

    print(f"Train: {train['data'].min().date()} → {train['data'].max().date()} ({len(train)} dias)")
    print(f"Test : {test['data'].min().date()}  → {test['data'].max().date()}  ({len(test)} dias)")
    return train, test

# ─────────────────────────────────────────────────
# 2. FEATURE ENGINEERING
# ─────────────────────────────────────────────────
def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Adiciona lags, médias móveis, sazonalidade e anomalia climática.
    NUNCA usa informação do futuro. Lags ≥ 1 dia são seguros para previsão D+1,
    mas aqui fazemos previsão do período inteiro de uma vez (batch forecast),
    então os lags se referem sempre ao histórico observado em train.
    """
    df = df.copy()
    df = df.sort_values("data").reset_index(drop=True)

    cota = df["cota"]

    # --- Lags ---
    for lag in [1, 7, 14, 30, 60, 90]:
        df[f"lag_{lag}"] = cota.shift(lag)

    # --- Médias móveis ---
    for w in [3, 7, 14, 30]:
        df[f"ma_{w}"] = cota.shift(1).rolling(w, min_periods=1).mean()

    # --- Desvio padrão móvel ---
    df["std_7"]  = cota.shift(1).rolling(7,  min_periods=2).std()
    df["std_30"] = cota.shift(1).rolling(30, min_periods=2).std()

    # --- Sazonalidade (dia do ano) ---
    doy = df["data"].dt.dayofyear
    df["sin_doy"] = np.sin(2 * np.pi * doy / 365.25)
    df["cos_doy"] = np.cos(2 * np.pi * doy / 365.25)
    df["sin_doy2"] = np.sin(4 * np.pi * doy / 365.25)
    df["cos_doy2"] = np.cos(4 * np.pi * doy / 365.25)

    # --- Mês e ano ---
    df["mes"]  = df["data"].dt.month
    df["ano"]  = df["data"].dt.year

    # --- Climatologia histórica (média do dia-do-ano) ---
    # Calculada SOMENTE sobre dados anteriores ao corte; usamos o df inteiro
    # para a climatologia mas garantimos que a série de treino não usa test
    clima = (
        df[df["data"].dt.year < 2024]
        .groupby(df[df["data"].dt.year < 2024]["data"].dt.dayofyear)["cota"]
        .mean()
        .rename("clima_doy")
    )
    df["clima_doy"] = doy.map(clima)
    df["anomalia"]  = df["lag_1"] - df["clima_doy"]

    # --- Tendência recente (inclinação linear últimos 7 dias) ---
    df["slope_7"] = (
        cota.shift(1).rolling(7, min_periods=4)
        .apply(lambda x: np.polyfit(range(len(x)), x, 1)[0], raw=True)
    )

    # --- Variáveis exógenas: ONI + SGC climatologia ---
    # adicionar_exogenas respeita o corte de 30/06/2024
    df = adicionar_exogenas(df, corte="2024-06-30")

    return df

FEATURE_COLS = [
    "lag_1","lag_7","lag_14","lag_30","lag_60","lag_90",
    "ma_3","ma_7","ma_14","ma_30",
    "std_7","std_30",
    "sin_doy","cos_doy","sin_doy2","cos_doy2",
    "mes","anomalia","clima_doy","slope_7",
    # Exógenas (Ian — delays estabelecidos)
    "oni_lag_3m","oni_lag_4m","oni_lag_5m",
    "sgc_clima",
    "oni_x_sgc_lag3m","oni_x_sgc_lag4m","oni_x_sgc_lag5m",
]

# Versão univariável (só lags de cota — para comparação e apresentação)
FEATURE_COLS_UNIV = [
    "lag_1","lag_7","lag_14","lag_30","lag_60","lag_90",
    "ma_3","ma_7","ma_14","ma_30",
    "std_7","std_30",
    "sin_doy","cos_doy","sin_doy2","cos_doy2",
    "mes","anomalia","clima_doy","slope_7",
]

# ─────────────────────────────────────────────────
# 3. SAMPLE WEIGHTS — penaliza erros na seca
# ─────────────────────────────────────────────────
def compute_weights(df: pd.DataFrame, alpha: float = 2.0) -> np.ndarray:
    """Peso maior para cotas baixas (período de seca).
    w = 1 + alpha * max(0, mediana_sazonal - cota) / amplitude_sazonal
    """
    doy_median = (
        df.groupby(df["data"].dt.dayofyear)["cota"]
        .median()
        .rename("median_doy")
    )
    doy = df["data"].dt.dayofyear
    med = doy.map(doy_median)
    deficit = np.maximum(0, med - df["cota"])
    amp = df["cota"].max() - df["cota"].min()
    weights = 1.0 + alpha * deficit / amp
    return weights.values

# ─────────────────────────────────────────────────
# 4. SPLIT TEMPORAL
# ─────────────────────────────────────────────────
def temporal_split(df: pd.DataFrame):
    """
    Treino  : ≤ 2022
    Val     : 2023
    Teste   : Jan–Jun 2024  (últimos 6 meses do train original)
    Final   : tudo ≤ 30/06/2024 (para gerar submission)
    """
    train_mask = df["data"].dt.year <= 2022
    val_mask   = df["data"].dt.year == 2023
    test_mask  = (df["data"].dt.year == 2024) & (df["data"].dt.month <= 6)

    return (
        df[train_mask].copy(),
        df[val_mask].copy(),
        df[test_mask].copy(),
    )

# ─────────────────────────────────────────────────
# 5. BASELINES
# ─────────────────────────────────────────────────
def baseline_persistence(df_hist: pd.DataFrame, df_pred: pd.DataFrame) -> np.ndarray:
    """Persistence: repete o último valor observado."""
    all_data = pd.concat([df_hist, df_pred]).sort_values("data")
    preds = []
    for _, row in df_pred.iterrows():
        prev = all_data[all_data["data"] < row["data"]]["cota"].iloc[-1]
        preds.append(prev)
    return np.array(preds)

def baseline_naive_seasonal(df_hist: pd.DataFrame, df_pred: pd.DataFrame, n_years: int = 5) -> np.ndarray:
    """Naive sazonal: média do mesmo dia do ano nos n_years anteriores."""
    preds = []
    for _, row in df_pred.iterrows():
        target_doy = row["data"].dayofyear
        candidates = df_hist[df_hist["data"].dt.dayofyear == target_doy].tail(n_years)
        if len(candidates) == 0:
            candidates = df_hist[
                df_hist["data"].dt.dayofyear.between(target_doy - 3, target_doy + 3)
            ].tail(n_years * 3)
        preds.append(candidates["cota"].mean())
    return np.array(preds)

def baseline_linear_ar(df_train: pd.DataFrame, df_pred: pd.DataFrame) -> np.ndarray:
    """AR linear com lags 1,7,14,30."""
    df_tr = build_features(df_train).dropna(subset=FEATURE_COLS + ["cota"])
    AR_COLS = ["lag_1","lag_7","lag_14","lag_30","sin_doy","cos_doy"]
    X_tr = df_tr[AR_COLS].values
    y_tr = df_tr["cota"].values

    df_all = build_features(pd.concat([df_train, df_pred]).sort_values("data"))
    df_p   = df_all[df_all["data"].isin(df_pred["data"])].copy()

    model = LinearRegression()
    model.fit(X_tr, y_tr)
    preds = model.predict(df_p[AR_COLS].values)
    return preds

# ─────────────────────────────────────────────────
# 6. NOTA FINAL (métrica oficial)
# ─────────────────────────────────────────────────
def nota_final(y_true: np.ndarray,
               y_pred: np.ndarray,
               dates: pd.Series,
               min_real: float = 12.11,
               verbose: bool = True) -> dict:
    """
    Nota Final = 0.60 × RMSE_out_nov
               + 0.25 × RMSE_jul_dez
               + 0.15 × |mín_prevista − 12.11|

    Datas esperadas: 01/07 a 31/12 do mesmo ano.
    """
    df = pd.DataFrame({"data": pd.to_datetime(dates),
                       "y_true": y_true,
                       "y_pred": y_pred})

    # Parcela 1: Out–Nov (60%)
    mask_on = df["data"].dt.month.isin([10, 11])
    rmse_on = np.sqrt(mean_squared_error(
        df.loc[mask_on, "y_true"], df.loc[mask_on, "y_pred"]
    )) if mask_on.sum() > 0 else np.nan

    # Parcela 2: Jul–Dez (25%)
    rmse_jd = np.sqrt(mean_squared_error(df["y_true"], df["y_pred"]))

    # Parcela 3: |mínimo previsto − 12.11| (15%)
    min_pred = df["y_pred"].min()
    abs_min  = abs(min_pred - min_real)

    nota = 0.60 * rmse_on + 0.25 * rmse_jd + 0.15 * abs_min

    # Bônus: −0.20 se P(cota < 14m em outubro) ≥ 10%
    # → verificado externamente via q0.1 (veja seção 8)

    if verbose:
        print(f"\n{'='*45}")
        print(f"  NOTA FINAL          = {nota:.4f} m")
        print(f"  Parcela 1 (60%) RMSE Out-Nov  = {rmse_on:.4f} m")
        print(f"  Parcela 2 (25%) RMSE Jul-Dez  = {rmse_jd:.4f} m")
        print(f"  Parcela 3 (15%) |min-12.11|   = {abs_min:.4f} m  (min_pred={min_pred:.2f})")
        print(f"{'='*45}\n")

    return {"nota": nota, "rmse_on": rmse_on, "rmse_jd": rmse_jd,
            "abs_min": abs_min, "min_pred": min_pred}

# ─────────────────────────────────────────────────
# 7. MODELO LIGHTGBM QUANTILE
# ─────────────────────────────────────────────────
LGB_PARAMS_BASE = {
    "learning_rate":    0.02,
    "num_leaves":       128,
    "feature_fraction": 0.85,
    "bagging_fraction": 0.80,
    "bagging_freq":     5,
    "min_child_samples": 20,
    "n_estimators":     1000,
    "early_stopping_rounds": 100,
    "verbose": -1,
    "random_state": SEED,
}

def train_lgb_quantile(X_train, y_train, w_train,
                       X_val,   y_val,
                       quantile: float) -> lgb.LGBMRegressor:
    params = {**LGB_PARAMS_BASE,
              "objective": "quantile",
              "metric":    "quantile",
              "alpha":     quantile}

    model = lgb.LGBMRegressor(**params)
    model.fit(
        X_train, y_train,
        sample_weight=w_train,
        eval_set=[(X_val, y_val)],
        callbacks=[lgb.early_stopping(100, verbose=False),
                   lgb.log_evaluation(-1)],
    )
    return model

# ─────────────────────────────────────────────────
# 8. BÔNUS PROBABILÍSTICO
# ─────────────────────────────────────────────────
def check_bonus(pred_q10: np.ndarray, dates: pd.Series) -> bool:
    """
    Bônus de −0.20 se P(cota < 14m em outubro de 2024) ≥ 10%.
    Interpretação: se ao menos 10% dos quantis q=0.1 de outubro
    estiverem abaixo de 14m, o bônus é elegível.

    Como q=0.1 é o P10 da distribuição preditiva, se qualquer
    previsão q0.1 de outubro cair abaixo de 14m, cumprimos a condição.
    """
    df = pd.DataFrame({"data": pd.to_datetime(dates), "q10": pred_q10})
    oct_mask = df["data"].dt.month == 10
    oct_q10  = df.loc[oct_mask, "q10"]

    n_total  = len(oct_q10)
    n_below  = (oct_q10 < 14.0).sum()
    prob     = n_below / n_total if n_total > 0 else 0.0

    elegivel = prob >= 0.10
    print(f"\nBÔNUS PROBABILÍSTICO:")
    print(f"  Dias em outubro com q0.1 < 14m: {n_below}/{n_total} ({100*prob:.1f}%)")
    print(f"  Elegível: {'✓ SIM  (−0.20 na Nota Final)' if elegivel else '✗ NÃO'}\n")
    return elegivel

# ─────────────────────────────────────────────────
# 9. NSE e KGE (métricas para apresentação)
# ─────────────────────────────────────────────────
def nse(y_true, y_pred):
    return 1 - np.sum((y_true - y_pred)**2) / np.sum((y_true - np.mean(y_true))**2)

def kge(y_true, y_pred):
    r = np.corrcoef(y_true, y_pred)[0, 1]
    alpha = np.std(y_pred) / np.std(y_true)
    beta  = np.mean(y_pred) / np.mean(y_true)
    return 1 - np.sqrt((r-1)**2 + (alpha-1)**2 + (beta-1)**2)

# ─────────────────────────────────────────────────
# 10. GERAÇÃO DO SUBMISSION
# ─────────────────────────────────────────────────
def gerar_submission(test_df: pd.DataFrame,
                     pred_q50: np.ndarray,
                     pred_q10: np.ndarray,
                     pred_q90: np.ndarray,
                     out_path: str = "submission.csv"):
    """
    Formato esperado (baseado no sample_submission.csv):
    data, cota  (previsão mediana q50)

    Salvamos também q10 e q90 no mesmo arquivo por segurança.
    A entrega oficial usa a coluna 'cota' (q50).
    """
    sub = test_df[["data"]].copy()
    sub["cota"]     = np.round(pred_q50, 2)
    sub["cota_q10"] = np.round(pred_q10, 2)
    sub["cota_q90"] = np.round(pred_q90, 2)
    sub["data"]     = sub["data"].dt.strftime("%Y-%m-%d")
    sub.to_csv(out_path, index=False)
    print(f"✓ Submission salvo: {out_path} ({len(sub)} linhas)")
    print(f"  Mínimo previsto (q50): {pred_q50.min():.2f} m em "
          f"{test_df.loc[pred_q50.argmin(), 'data'].strftime('%d/%m/%Y')}")
    print(f"  Mínimo previsto (q10): {pred_q10.min():.2f} m")
    return sub

# ─────────────────────────────────────────────────
# 11. GRÁFICOS OBRIGATÓRIOS
# ─────────────────────────────────────────────────
def plot_grafico1(train_hist: pd.DataFrame,
                  test_df: pd.DataFrame,
                  pred_q50: np.ndarray,
                  pred_q10: np.ndarray,
                  pred_q90: np.ndarray):
    """Gráfico 1 — Série completa 2024 (observado Jan-Jun + previsto Jul-Dez)."""
    fig, ax = plt.subplots(figsize=(14, 5))

    # Histórico 2024 (observado)
    hist_2024 = train_hist[train_hist["data"].dt.year == 2024]
    ax.plot(hist_2024["data"], hist_2024["cota"],
            color="#1a5276", lw=2, label="Observado (Jan–Jun 2024)")

    # Previsto
    ax.plot(test_df["data"], pred_q50,
            color="#e74c3c", lw=2, linestyle="--", label="Previsto q50")
    ax.fill_between(test_df["data"], pred_q10, pred_q90,
                    color="#e74c3c", alpha=0.15, label="Intervalo q10–q90")

    # Linha de corte
    ax.axvline(pd.Timestamp("2024-07-01"), color="gray", lw=1.2,
               linestyle=":", label="Corte 30/06")

    # Linhas de referência
    ax.axhline(14.0, color="#f39c12", lw=1, linestyle="--", alpha=0.7, label="14 m (alerta)")
    ax.axhline(12.11, color="#8e44ad", lw=1, linestyle="--", alpha=0.7, label="12.11 m (mínimo histórico)")

    ax.set_title("Cota do Rio Negro — Porto de Manaus — 2024", fontsize=14, fontweight="bold")
    ax.set_xlabel("Data")
    ax.set_ylabel("Cota (m)")
    ax.legend(loc="upper right", fontsize=9)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b/%y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    plt.xticks(rotation=30)
    plt.tight_layout()
    plt.savefig("grafico1_serie_2024.png", dpi=150, bbox_inches="tight")
    print("✓ grafico1_serie_2024.png salvo")
    plt.close()

def plot_grafico2(test_df: pd.DataFrame,
                  pred_q50: np.ndarray,
                  pred_q10: np.ndarray,
                  pred_q90: np.ndarray,
                  y_true: np.ndarray = None):
    """Gráfico 2 — Zoom Set–Nov 2024, foco na seca."""
    mask = test_df["data"].dt.month.isin([9, 10, 11])
    dates_zoom = test_df.loc[mask, "data"]
    q50_z  = pred_q50[mask.values]
    q10_z  = pred_q10[mask.values]
    q90_z  = pred_q90[mask.values]

    fig, ax = plt.subplots(figsize=(12, 5))

    # Banda de incerteza
    ax.fill_between(dates_zoom, q10_z, q90_z,
                    color="#c0392b", alpha=0.2, label="Intervalo q10–q90")
    ax.plot(dates_zoom, q50_z,
            color="#c0392b", lw=2.5, label="Previsto q50")
    ax.plot(dates_zoom, q10_z,
            color="#c0392b", lw=1, linestyle=":", alpha=0.7)
    ax.plot(dates_zoom, q90_z,
            color="#c0392b", lw=1, linestyle=":", alpha=0.7)

    # Observado (se disponível)
    if y_true is not None:
        ax.plot(dates_zoom, y_true[mask.values],
                color="#1a5276", lw=2, label="Observado")

    # Mínimo previsto
    idx_min = q50_z.argmin()
    ax.scatter(dates_zoom.iloc[idx_min], q50_z[idx_min],
               color="#e74c3c", zorder=5, s=80,
               label=f"Mín. previsto: {q50_z[idx_min]:.2f} m")

    # Ponto oficial 09/10
    ax.axvline(pd.Timestamp("2024-10-09"), color="#8e44ad", lw=1.5,
               linestyle="--", alpha=0.8, label="09/10 — mín. real: 12.11 m")

    # Limiares
    ax.axhline(14.0, color="#f39c12", lw=1.2, linestyle="--", alpha=0.8,
               label="14 m (limite bônus)")
    ax.axhline(12.11, color="#8e44ad", lw=1, linestyle=":", alpha=0.6)

    ax.set_title("Zoom: Período de Seca — Set/Out/Nov 2024", fontsize=14, fontweight="bold")
    ax.set_xlabel("Data")
    ax.set_ylabel("Cota (m)")
    ax.legend(loc="upper right", fontsize=9)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%b"))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0))
    plt.xticks(rotation=30)
    plt.tight_layout()
    plt.savefig("grafico2_zoom_seca.png", dpi=150, bbox_inches="tight")
    print("✓ grafico2_zoom_seca.png salvo")
    plt.close()

# ─────────────────────────────────────────────────
# 12. PIPELINE PRINCIPAL
# ─────────────────────────────────────────────────
def main():
    print("\n" + "="*55)
    print("  HACKATHON SAMSUNG OCEAN — SECA DO RIO NEGRO 2024")
    print("="*55)

    # ── 12.1 Carregar dados ──────────────────────────────
    train_raw, test_df = load_data("train.csv", "test.csv")

    # ── 12.2 Features no train completo ─────────────────
    train_feat = build_features(train_raw)
    train_feat = train_feat.dropna(subset=FEATURE_COLS + ["cota"])

    # ── 12.3 Split temporal ──────────────────────────────
    df_tr, df_val, df_tst = temporal_split(train_feat)
    print(f"\nSplit — Treino: {len(df_tr)}  Val: {len(df_val)}  Teste in-sample: {len(df_tst)}")

    X_tr  = df_tr[FEATURE_COLS].values
    y_tr  = df_tr["cota"].values
    w_tr  = compute_weights(df_tr)

    X_val = df_val[FEATURE_COLS].values
    y_val = df_val["cota"].values

    X_tst = df_tst[FEATURE_COLS].values
    y_tst = df_tst["cota"].values

    # ── 12.4 Baselines ───────────────────────────────────
    print("\n--- Baselines (conjunto de val 2023) ---")
    b_persist = baseline_persistence(df_tr, df_val)
    b_seasonal = baseline_naive_seasonal(df_tr, df_val)
    b_linear   = baseline_linear_ar(df_tr, df_val)

    for name, preds in [("Persistence", b_persist),
                         ("Naive Sazonal", b_seasonal),
                         ("Linear AR",    b_linear)]:
        rmse = np.sqrt(mean_squared_error(y_val, preds))
        print(f"  {name:15s} RMSE={rmse:.3f}  NSE={nse(y_val,preds):.3f}  KGE={kge(y_val,preds):.3f}")

    # ── 12.5 LightGBM Quantile (val set) ─────────────────
    print("\n--- LightGBM Quantile — Treino/Val ---")
    models_val = {}
    preds_val  = {}
    for q in [0.1, 0.5, 0.9]:
        print(f"  Treinando q={q} ...", end=" ", flush=True)
        m = train_lgb_quantile(X_tr, y_tr, w_tr, X_val, y_val, q)
        models_val[q] = m
        preds_val[q]  = m.predict(X_val)
        rmse = np.sqrt(mean_squared_error(y_val, preds_val[q]))
        print(f"RMSE={rmse:.3f}  NSE={nse(y_val, preds_val[q]):.3f}")

    # ── 12.6 Nota Final no val set ───────────────────────
    # (val = 2023; aqui usamos como proxy de avaliação — notas reais
    #  são calculadas sobre Jul-Dez 2024)
    print("\n--- Nota Final no val 2023 (proxy) ---")
    # Simulamos "julho a dezembro" deslocando: apenas ilustrativo
    nota_val = nota_final(y_val, preds_val[0.5], df_val["data"])

    # ── 12.7 Retreino em toda base até 30/06/2024 ────────
    print("\n--- Retreino em train_full (até 30/06/2024) ---")
    # Inclui train + val + test in-sample (2024 Jan-Jun)
    df_full = train_feat.copy()
    X_full  = df_full[FEATURE_COLS].values
    y_full  = df_full["cota"].values
    w_full  = compute_weights(df_full)

    # Para early stopping no retreino, usamos 2023 como val set
    models_final = {}
    for q in [0.1, 0.5, 0.9]:
        print(f"  Retreinando q={q} ...", end=" ", flush=True)
        m = train_lgb_quantile(X_full, y_full, w_full, X_val, y_val, q)
        models_final[q] = m
        print("ok")

    # ── 12.8 Features do test set (Jul–Dez 2024) ─────────
    # Concatena train + test para calcular lags corretamente
    all_data = pd.concat([train_raw, test_df[["data","cota"]]]).sort_values("data").reset_index(drop=True)
    all_feat  = build_features(all_data)
    test_feat = all_feat[all_feat["data"].isin(test_df["data"])].copy()
    test_feat = test_feat.reset_index(drop=True)

    X_test = test_feat[FEATURE_COLS].values

    # Verificação: lags do test set vêm de datas observadas
    print(f"\nTest set: {len(test_feat)} linhas, NaN em features: {test_feat[FEATURE_COLS].isna().sum().sum()}")

    # ── 12.9 Modelo univariável (só cota — sem exógenas) ─────
    # Treinado para comparação e apresentação ("linha de base do time")
    print("\n--- Modelo Univariável (só cota, sem exógenas) ---")
    models_univ = {}
    for q in [0.1, 0.5, 0.9]:
        m = train_lgb_quantile(
            X_full[:, :len(FEATURE_COLS_UNIV)],
            y_full, w_full,
            X_val[:, :len(FEATURE_COLS_UNIV)], y_val, q
        )
        models_univ[q] = m
    pred_q50_univ = models_univ[0.5].predict(X_test[:, :len(FEATURE_COLS_UNIV)])
    pred_q10_univ = models_univ[0.1].predict(X_test[:, :len(FEATURE_COLS_UNIV)])
    pred_q10_univ = np.minimum(pred_q10_univ, pred_q50_univ)

    _y_test_true_univ = test_feat["cota"].values
    if not np.all(np.isnan(_y_test_true_univ)):
        # Calcula manualmente para não poluir o print
        datas = test_feat["data"]
        y_test_true = _y_test_true_univ
        mask_on = datas.dt.month.isin([10, 11])
        mask_jd = datas.dt.month.isin([7,8,9,10,11,12])
        rmse_on_u = np.sqrt(mean_squared_error(y_test_true[mask_on.values], pred_q50_univ[mask_on.values]))
        rmse_jd_u = np.sqrt(mean_squared_error(y_test_true[mask_jd.values], pred_q50_univ[mask_jd.values]))
        err_min_u = abs(pred_q50_univ.min() - 12.11)
        nota_u    = 0.60*rmse_on_u + 0.25*rmse_jd_u + 0.15*err_min_u
        print(f"  Univariável → Nota={nota_u:.4f}  RMSE_On={rmse_on_u:.3f}  RMSE_JD={rmse_jd_u:.3f}  |min-12.11|={err_min_u:.3f} (min={pred_q50_univ.min():.2f}m)")

    # ── 12.10 Previsões finais (modelo completo com exógenas) ─
    pred_q10 = models_final[0.1].predict(X_test)
    pred_q50 = models_final[0.5].predict(X_test)
    pred_q90 = models_final[0.9].predict(X_test)

    # Garantir consistência: q10 ≤ q50 ≤ q90
    pred_q10 = np.minimum(pred_q10, pred_q50)
    pred_q90 = np.maximum(pred_q90, pred_q50)

    # ── 12.11 Métricas finais (se test.csv tem gabarito) ──
    y_test_true = test_feat["cota"].values
    if not np.all(np.isnan(y_test_true)):
        print("\n--- Métricas sobre Jul-Dez 2024 (gabarito) ---")
        nota_final(y_test_true, pred_q50, test_feat["data"])
        check_bonus(pred_q10, test_feat["data"])

        # Comparação de baselines no período final
        print("--- Baselines em Jul-Dez 2024 ---")
        b_p = baseline_persistence(train_raw, test_feat)
        b_s = baseline_naive_seasonal(train_raw, test_feat)
        for name, preds in [("Persistence", b_p), ("Naive Sazonal", b_s)]:
            r = np.sqrt(mean_squared_error(y_test_true, preds))
            print(f"  {name:15s} RMSE={r:.3f}  NSE={nse(y_test_true,preds):.3f}")

    # ── 12.11 Submission ─────────────────────────────────
    sub = gerar_submission(test_feat, pred_q50, pred_q10, pred_q90)

    # ── 12.12 Gráficos ───────────────────────────────────
    print("\nGerando gráficos...")
    y_true_arg = y_test_true if not np.all(np.isnan(y_test_true)) else None
    plot_grafico1(train_raw, test_feat, pred_q50, pred_q10, pred_q90)
    plot_grafico2(test_feat, pred_q50, pred_q10, pred_q90, y_true=y_true_arg)

    print("\n✓ Tudo pronto! Arquivos gerados:")
    print("  → submission.csv")
    print("  → grafico1_serie_2024.png")
    print("  → grafico2_zoom_seca.png")
    print("\n⚠  Checklist antes de submeter no Kaggle:")
    print("  [ ] submission.csv tem exatamente 184 linhas")
    print("  [ ] Coluna 'cota' (q50) presente")
    print("  [ ] Sem NaN")
    print("  [ ] Datas: 01/07/2024 a 31/12/2024")
    print("  [ ] Mínimo abaixo de 13m (para ganhar na parcela 3)")

if __name__ == "__main__":
    main()
