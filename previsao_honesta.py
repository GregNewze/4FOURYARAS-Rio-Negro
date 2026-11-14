"""
PREVISÃO HONESTA — recursiva, sem vazamento.
O modelo só enxerga cota até a data de corte. Para cada dia seguinte,
os lags vêm das PRÓPRIAS previsões anteriores (não da cota real).

Uso: python previsao_honesta.py
Gera: submission_honesta.csv, grafico_honesto_2024.png, grafico_backtest_2023.png
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, lightgbm as lgb
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from hackathon_rio_negro import (load_data, build_features, compute_weights,
                                 FEATURE_COLS, FEATURE_COLS_UNIV, LGB_PARAMS_BASE)
from exogenas_delays import adicionar_exogenas

QS = [0.1, 0.5, 0.9]


def nota(y, p, datas):
    d = pd.to_datetime(pd.Series(datas)).reset_index(drop=True)
    on = d.dt.month.isin([10, 11]).values
    r_on = np.sqrt(np.mean((y[on] - p[on]) ** 2))
    r_jd = np.sqrt(np.mean((y - p) ** 2))
    emin = abs(p.min() - y.min())
    return 0.60 * r_on + 0.25 * r_jd + 0.15 * emin, r_on, r_jd, emin


def treinar(feat, cols, corte, q):
    """Early stopping no último ano antes do corte; depois retreina tudo com n fixo."""
    feat = feat[feat["data"] <= corte].dropna(subset=cols + ["cota"])
    ano_val = pd.Timestamp(corte).year - 1
    tr, va = feat[feat["data"].dt.year < ano_val], feat[feat["data"].dt.year == ano_val]
    p = {**LGB_PARAMS_BASE, "objective": "quantile", "alpha": q}
    p.pop("early_stopping_rounds")
    m = lgb.LGBMRegressor(**p).fit(tr[cols], tr["cota"], sample_weight=compute_weights(tr),
                                   eval_set=[(va[cols], va["cota"])],
                                   callbacks=[lgb.early_stopping(100, verbose=False)])
    n = max(m.best_iteration_ or 200, 50)
    p["n_estimators"] = n
    return lgb.LGBMRegressor(**p).fit(feat[cols], feat["cota"], sample_weight=compute_weights(feat))


def prever_recursivo(modelo, hist, datas_fut, cols, clima, exo):
    """hist: Series de cota indexada por data (só até o corte)."""
    h = list(hist.values)
    out = []
    for d in datas_fut:
        a = np.array(h)
        doy = d.dayofyear
        f = {f"lag_{k}": a[-k] for k in [1, 7, 14, 30, 60, 90]}
        f.update({f"ma_{w}": a[-w:].mean() for w in [3, 7, 14, 30]})
        f["std_7"], f["std_30"] = a[-7:].std(ddof=1), a[-30:].std(ddof=1)
        f["sin_doy"], f["cos_doy"] = np.sin(2*np.pi*doy/365.25), np.cos(2*np.pi*doy/365.25)
        f["sin_doy2"], f["cos_doy2"] = np.sin(4*np.pi*doy/365.25), np.cos(4*np.pi*doy/365.25)
        f["mes"] = d.month
        f["clima_doy"] = clima.get(doy, np.nan)
        f["anomalia"] = f["lag_1"] - f["clima_doy"]
        f["slope_7"] = np.polyfit(range(7), a[-7:], 1)[0]
        if exo is not None:
            f.update(exo.loc[d].to_dict())
        y = float(modelo.predict(pd.DataFrame([f])[cols])[0])
        out.append(y); h.append(y)
    return np.array(out)


def rodar(train_raw, corte, datas_fut, cols, usar_exo):
    hist_raw = train_raw[train_raw["data"] <= corte]
    feat = build_features(hist_raw)
    ano_c = pd.Timestamp(corte).year
    base = hist_raw[hist_raw["data"].dt.year < ano_c]
    clima = base.groupby(base["data"].dt.dayofyear)["cota"].mean().to_dict()
    exo = None
    if usar_exo:
        ex = adicionar_exogenas(pd.DataFrame({"data": pd.date_range("2010-01-01", datas_fut[-1])}),
                                corte="2024-06-30")
        exo = ex.set_index("data").ffill()[[c for c in cols if c.startswith(("oni", "sgc"))]]
    serie = hist_raw.set_index("data")["cota"]
    preds = {}
    for q in QS:
        m = treinar(feat, cols, corte, q)
        preds[q] = prever_recursivo(m, serie, datas_fut, cols, clima, exo)
    # baseline: climatologia + anomalia de 30/06 decaindo
    anom0 = serie.iloc[-1] - clima[serie.index[-1].dayofyear]
    dec = np.exp(-np.arange(1, len(datas_fut) + 1) / 60)
    preds["clima"] = np.array([clima[d.dayofyear] for d in datas_fut]) + anom0 * dec
    return preds


def plot(datas, preds, y, hist, titulo, arq):
    fig, ax = plt.subplots(figsize=(13, 5))
    h = hist[hist["data"] >= datas[0] - pd.Timedelta(days=180)]
    ax.plot(h["data"], h["cota"], c="#1a5276", lw=2, label="Observado até o corte")
    ax.fill_between(datas, preds[0.1], preds[0.9], color="#c0392b", alpha=.15, label="Faixa q10–q90")
    ax.plot(datas, preds[0.5], c="#c0392b", lw=2.2, label="Previsto q50 (recursivo)")
    ax.plot(datas, preds["clima"], c="#7f8c8d", lw=1.4, ls="--", label="Baseline climatologia+anomalia")
    if y is not None:
        ax.plot(datas, y, c="black", lw=1.6, ls=":", label="Real")
    ax.axhline(14, c="#f39c12", lw=1, ls="--", alpha=.7)
    ax.axvline(datas[0], c="gray", ls=":")
    ax.set_title(titulo, fontweight="bold"); ax.set_ylabel("Cota (m)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b/%y")); ax.legend(fontsize=8)
    ax.grid(alpha=.25); plt.tight_layout(); plt.savefig(arq, dpi=150); plt.close()


if __name__ == "__main__":
    train_raw, test_df = load_data()

    # ── BACKTEST 2023 (não toca no gabarito de 2024) ──
    d23 = pd.date_range("2023-07-01", "2023-12-31")
    y23 = train_raw.set_index("data").loc[d23, "cota"].values
    print("\n=== BACKTEST Jul–Dez 2023 (corte 30/06/2023) ===")
    for nome, cols, exo in [("Univariável", FEATURE_COLS_UNIV, False),
                            ("Com exógenas", FEATURE_COLS, True)]:
        p = rodar(train_raw, "2023-06-30", d23, cols, exo)
        n = nota(y23, p[0.5], d23)
        print(f"  {nome:13s} Nota={n[0]:.3f}  RMSE_ON={n[1]:.2f}  RMSE_JD={n[2]:.2f}  |Δmin|={n[3]:.2f}  (min prev {p[0.5].min():.2f} / real {y23.min():.2f})")
        if exo: p23 = p
    n = nota(y23, p23["clima"], d23)
    print(f"  {'Climatologia':13s} Nota={n[0]:.3f}  (min prev {p23['clima'].min():.2f})")
    plot(d23, p23, y23, train_raw, "Backtest honesto — Jul–Dez 2023 (corte 30/06/2023)", "grafico_backtest_2023.png")

    # ── PREVISÃO 2024 (corte 30/06/2024) ──
    d24 = pd.DatetimeIndex(test_df["data"])
    print("\n=== PREVISÃO Jul–Dez 2024 (corte 30/06/2024) ===")
    res = {}
    for nome, cols, exo in [("Univariável", FEATURE_COLS_UNIV, False),
                            ("Com exógenas", FEATURE_COLS, True)]:
        res[nome] = rodar(train_raw, "2024-06-30", d24, cols, exo)
        print(f"  {nome:13s} min q50 = {res[nome][0.5].min():.2f} m em {d24[res[nome][0.5].argmin()].date()}")
    p = res["Com exógenas"]
    pd.DataFrame({"data": d24.strftime("%Y-%m-%d"), "cota": p[0.5].round(2),
                  "cota_q10": np.minimum(p[0.1], p[0.5]).round(2),
                  "cota_q90": np.maximum(p[0.9], p[0.5]).round(2)}).to_csv("submission_honesta.csv", index=False)
    print("  → submission_honesta.csv salvo")

    # Avaliação local contra gabarito (SÓ PARA CONFERIR — não usar para tunar)
    y24 = test_df["cota"].values
    if not np.isnan(y24).all():
        print("\n=== Conferência contra gabarito 2024 (não tunar com isso!) ===")
        for nome, pr in list(res.items()) + [("Climatologia", {0.5: res["Com exógenas"]["clima"]})]:
            n = nota(y24, pr[0.5], d24)
            print(f"  {nome:13s} Nota={n[0]:.3f}  RMSE_ON={n[1]:.2f}  RMSE_JD={n[2]:.2f}  |Δmin|={n[3]:.2f}")
        oct_ = d24.month == 10
        print(f"  Bônus: q10<14m em {np.mean(p[0.1][oct_] < 14)*100:.0f}% dos dias de outubro")
        plot(d24, p, y24, train_raw, "Previsão honesta — Jul–Dez 2024 (corte 30/06/2024)", "grafico_honesto_2024.png")
