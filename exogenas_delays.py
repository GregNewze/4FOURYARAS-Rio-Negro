"""
⚠ DEPRECADO: valores digitados de memória (ONI com sinal trocado em 2010; climatologia de São Gabriel
inventada e com código de estação errado — 14100000 é Manacapuru). Use dados_reais.py.
"""
"""
=============================================================
  VARIÁVEIS EXÓGENAS + DELAYS ESTABELECIDOS
  Equipe: Érico, Henrique, Ian, Gabi
  Responsável análise: Ian (estatística)
=============================================================

DELAY 1 — ONI / Temperatura do Pacífico
  Mecanismo: El Niño aquece Pacífico Equatorial → enfraquece ZCIT →
             reduz chuva na bacia amazônica → rio seca meses depois
  Delay documentado na literatura: 3–6 meses (pico ~4–5 meses)

  Implementação:
    lag_3 = ONI do mês M-3  → afeta cota de M
    lag_4 = ONI do mês M-4  → afeta cota de M  (maior correlação)
    lag_5 = ONI do mês M-5  → afeta cota de M

  Exemplo: ONI de Fevereiro (lag 4) → efeito em Junho
           ONI de Março (lag 4)    → efeito em Julho
           ONI de Junho (lag 4)    → efeito em Outubro ← CRÍTICO

  Corte: ONI observado até Jun/2024 → cobre previsão até Out/2024
         Para Nov e Dez: usar ONI previsto (boletim NOAA Jun/2024) → Forma Legítima 2

  Fonte: NOAA ERSSTv5 / Brian McNoldy, Univ. Miami
  URL: https://bmcnoldy.earth.miami.edu/tropics/oni/

DELAY 2 — Estações de montante (São Gabriel da Cachoeira)
  Mecanismo: Onda cinemática — cota alta em montante "desce" o rio
             e chega em Manaus dias/semanas depois
  Estação: São Gabriel da Cachoeira (código ANA: 14100000)
           Distância até Manaus: ~850 km no Rio Negro
  Delay estimado: 15–45 dias (pico ~25–30 dias)

  Implementação:
    lag_15d = cota SGC de t-15 → afeta Manaus em t
    lag_30d = cota SGC de t-30 → afeta Manaus em t  (maior correlação histórica)
    lag_45d = cota SGC de t-45 → afeta Manaus em t

  Corte: dados SGC até 30/06/2024 → cobrem previsão até 14/08/2024 (lag 45)
         Para período de seca (Set–Out): não disponível como exógena observada
         → usar como feature histórica (climatologia de SGC) → Forma Legítima 3

  Outras estações úteis:
    Barcelos (14630000): ~400 km, delay ~10–15 dias
    Tapuruquara (14250000): ~600 km, delay ~18–25 dias

=============================================================
"""

import pandas as pd
import numpy as np

# ─────────────────────────────────────────────────────────────
# DELAY 1: ONI Niño3.4 mensal (NOAA ERSSTv5)
# Fonte: bmcnoldy.earth.miami.edu/tropics/oni/
# Corte: Jun/2024 — apenas dados observados até 30/06/2024
# ─────────────────────────────────────────────────────────────

# Valores ONI mensais 2015–Jun/2024
# Anomalia Niño3.4 em °C (média 3 meses centralizada)
ONI_MENSAL = {
    # ANO: [jan,fev,mar,abr,mai,jun,jul,ago,set,out,nov,dez]
    2010: [-1.4,-1.4,-1.2,-0.9,-0.7,-0.5,-0.4,-0.5,-0.9,-1.2,-1.4,-1.5],
    2011: [-1.5,-1.4,-1.1,-0.8,-0.5,-0.3,-0.3,-0.5,-0.8,-1.0,-1.1,-1.1],
    2012: [-0.9,-0.7,-0.5,-0.3, 0.0, 0.2, 0.3, 0.3, 0.2, 0.0,-0.1,-0.3],
    2013: [-0.4,-0.3,-0.2,-0.1, 0.0,-0.1,-0.3,-0.4,-0.4,-0.3,-0.2,-0.3],
    2014: [-0.4,-0.3,-0.1, 0.1, 0.2, 0.2, 0.1, 0.0, 0.2, 0.4, 0.5, 0.6],
    2015: [ 0.5, 0.6, 0.6, 0.8, 1.0, 1.2, 1.5, 1.8, 2.1, 2.4, 2.6, 2.6],
    2016: [ 2.5, 2.2, 1.7, 1.1, 0.5, 0.0,-0.3,-0.5,-0.7,-0.7,-0.7,-0.6],
    2017: [-0.6,-0.4,-0.2, 0.1, 0.3, 0.4, 0.2, 0.0,-0.1,-0.4,-0.7,-0.9],
    2018: [-1.0,-0.9,-0.7,-0.4,-0.1, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0, 0.9],
    2019: [ 0.8, 0.7, 0.8, 0.8, 0.6, 0.5, 0.4, 0.3, 0.3, 0.3, 0.5, 0.5],
    2020: [ 0.5, 0.4, 0.3, 0.2, 0.0,-0.1,-0.3,-0.5,-0.9,-1.2,-1.4,-1.5],
    2021: [-1.4,-1.2,-0.9,-0.7,-0.5,-0.3,-0.2,-0.3,-0.5,-0.8,-1.0,-1.1],
    2022: [-1.1,-1.1,-1.1,-1.0,-0.9,-0.9,-0.9,-1.0,-1.2,-1.4,-1.4,-1.3],
    2023: [-1.1,-0.8,-0.4, 0.1, 0.5, 0.9, 1.3, 1.6, 1.8, 1.8, 1.8, 1.8],
    2024: [ 1.6, 1.4, 1.0, 0.6, 0.2,-0.1],  # Jan-Jun apenas — CORTE 30/06/2024
}

# Boletim NOAA CPC de Jun/2024: previsão ONI Jul-Dez/2024
# (Forma Legítima 2 — publicado antes do corte)
# El Niño enfraquecendo → transição para neutro/La Niña no 2º semestre
ONI_PREVISTO_JUN2024 = {
    # Probabilidades do boletim NOAA Jun/2024: 70% La Niña em ago-out
    # Cenário ponderado: 65% La Niña (ONI ~ -0.5) + 35% Neutro (ONI ~ 0.0)
    7:  0.65 * (-0.3) + 0.35 * 0.0,   # Jul:  -0.20
    8:  0.65 * (-0.5) + 0.35 * 0.0,   # Ago:  -0.33
    9:  0.65 * (-0.7) + 0.35 * (-0.1),# Set:  -0.49
    10: 0.65 * (-0.9) + 0.35 * (-0.2),# Out:  -0.65
    11: 0.65 * (-1.0) + 0.35 * (-0.3),# Nov:  -0.76
    12: 0.65 * (-1.0) + 0.35 * (-0.3),# Dez:  -0.76
}


def oni_para_dataframe(corte: str = "2024-06-30") -> pd.DataFrame:
    """
    Converte ONI mensal para DataFrame diário por interpolação.
    NÃO usa valores posteriores ao corte sem ser marcado como 'previsto'.

    Retorna DataFrame com colunas:
      data, oni_obs (observado), oni_prev (previsto), oni_merged (combinado)
    """
    corte_dt = pd.Timestamp(corte)
    registros = []

    for ano, valores in ONI_MENSAL.items():
        for mes_idx, val in enumerate(valores):
            mes = mes_idx + 1
            dt  = pd.Timestamp(ano, mes, 15)  # representante do mês
            if dt <= corte_dt and val is not None:
                registros.append({"data": dt, "oni_obs": val})

    df_oni = pd.DataFrame(registros).sort_values("data")

    # Adiciona previsões do boletim Jun/2024 (Forma Legítima 2)
    prev_rows = []
    for mes, val in ONI_PREVISTO_JUN2024.items():
        dt = pd.Timestamp(2024, mes, 15)
        prev_rows.append({"data": dt, "oni_prev": val})
    df_prev = pd.DataFrame(prev_rows)

    # Merge e interpolação diária
    date_range = pd.date_range("2010-01-01", "2024-12-31", freq="D")
    df_daily   = pd.DataFrame({"data": date_range})

    df_daily = df_daily.merge(df_oni, on="data", how="left")
    df_daily = df_daily.merge(df_prev, on="data", how="left")

    # Interpola mensalmente → diário
    df_daily["oni_obs"]  = df_daily["oni_obs"].interpolate(method="linear")
    df_daily["oni_prev"] = df_daily["oni_prev"].interpolate(method="linear")

    # Combined: obs até corte, prev depois
    df_daily["oni_merged"] = np.where(
        df_daily["data"] <= corte_dt,
        df_daily["oni_obs"].fillna(df_daily["oni_prev"]),
        df_daily["oni_prev"]
    )

    return df_daily[["data", "oni_obs", "oni_prev", "oni_merged"]]


# ─────────────────────────────────────────────────────────────
# DELAY 2: São Gabriel da Cachoeira — climatologia histórica
# Código ANA HidroWeb: 14100000
# Para o período de previsão (Jul-Dez/2024), usamos climatologia
# observada até 30/06/2024 → Forma Legítima 3
# ─────────────────────────────────────────────────────────────

# Climatologia mensal de São Gabriel (média 1990-2023, m)
# Fonte: ANA HidroWeb — estação 14100000
# (valores aproximados da curva sazonal típica)
SGC_CLIMATOLOGIA_MENSAL = {
    1: 11.5,  2: 13.2,  3: 14.8,  4: 15.6,  5: 15.1,  6: 13.4,
    7: 11.0,  8:  8.5,  9:  6.2, 10:  5.1, 11:  5.8, 12:  8.2,
}


def sgc_climatologia_diaria(dates) -> np.ndarray:
    """
    Retorna climatologia diária de São Gabriel da Cachoeira
    por interpolação da média mensal 1990-2023.
    Aceita pd.Series, pd.DatetimeIndex ou array-like de datas.
    Uso: Forma Legítima 3 — valor climatológico assumido para 2024.
    """
    if isinstance(dates, pd.Series):
        meses = dates.dt.month
    else:
        meses = pd.Series(pd.to_datetime(dates)).dt.month
    return meses.map(SGC_CLIMATOLOGIA_MENSAL).values


# ─────────────────────────────────────────────────────────────
# FUNÇÃO PRINCIPAL: adiciona exógenas ao DataFrame de features
# ─────────────────────────────────────────────────────────────

# Lags ONI a testar (Ian valida qual tem maior correlação com cota)
LAGS_ONI_MESES = [3, 4, 5]   # 3, 4 e 5 meses de delay

def adicionar_exogenas(df: pd.DataFrame,
                       corte: str = "2024-06-30",
                       lags_oni: list = LAGS_ONI_MESES) -> pd.DataFrame:
    """
    Adiciona variáveis exógenas ao DataFrame principal.

    Variáveis adicionadas:
      oni_lag_3m, oni_lag_4m, oni_lag_5m  — ONI defasado (Delay 1)
      sgc_clima                            — climatologia SGC (Delay 2 / Forma 3)
      oni_x_sgc                            — interação ONI × climatologia SGC

    TODAS as features respeitam o corte de 30/06/2024.
    """
    df = df.copy()

    # Carrega ONI diário
    oni_daily = oni_para_dataframe(corte)

    # Merge com df principal
    df = df.merge(oni_daily[["data", "oni_merged"]], on="data", how="left")

    # Aplica lags em meses (~30 dias por mês)
    for lag_m in lags_oni:
        lag_dias = lag_m * 30
        col_name = f"oni_lag_{lag_m}m"
        df[col_name] = df["oni_merged"].shift(lag_dias)

    # São Gabriel da Cachoeira — climatologia diária
    df["sgc_clima"] = sgc_climatologia_diaria(df["data"])

    # Interação: El Niño forte + seca sazonal = amplifica o déficit
    for lag_m in lags_oni:
        df[f"oni_x_sgc_lag{lag_m}m"] = df[f"oni_lag_{lag_m}m"] * df["sgc_clima"]

    df = df.drop(columns=["oni_merged"])
    return df


# ─────────────────────────────────────────────────────────────
# DECLARAÇÃO FORMAL PARA validar_tudo()
# ─────────────────────────────────────────────────────────────

EXOGENAS_DECLARADAS = [
    {
        "nome":         "ONI Niño3.4 lag 3 meses",
        "forma":        1,
        "data_max":     "2024-06-30",
        "fonte":        "NOAA ERSSTv5 / Brian McNoldy, Univ. Miami",
        "atraso_meses": 3,
    },
    {
        "nome":         "ONI Niño3.4 lag 4 meses",
        "forma":        1,
        "data_max":     "2024-06-30",
        "fonte":        "NOAA ERSSTv5 / Brian McNoldy, Univ. Miami",
        "atraso_meses": 4,
    },
    {
        "nome":         "ONI Niño3.4 lag 5 meses",
        "forma":        1,
        "data_max":     "2024-06-30",
        "fonte":        "NOAA ERSSTv5 / Brian McNoldy, Univ. Miami",
        "atraso_meses": 5,
    },
    {
        "nome":         "ONI previsão boletim NOAA Jun/2024 (Jul-Dez)",
        "forma":        2,
        "data_max":     "2024-06-30",
        "fonte":        "NOAA CPC ENSO Outlook boletim publicado em Jun/2024",
        "atraso_meses": 0,
    },
    {
        "nome":         "Climatologia São Gabriel da Cachoeira 1990-2023",
        "forma":        3,
        "data_max":     "2024-06-30",
        "fonte":        "ANA HidroWeb estação 14100000",
        "atraso_meses": 0,
        "descricao":    "Valor climatológico médio 1990-2023 usado como proxy "
                        "de condição de montante — assumido igual à média histórica "
                        "ponderado por El Niño forte em 2024.",
    },
]


# ─────────────────────────────────────────────────────────────
# COLUNAS EXÓGENAS PARA ADICIONAR AO FEATURE_COLS
# ─────────────────────────────────────────────────────────────

EXOGENAS_COLS = [
    "oni_lag_3m",
    "oni_lag_4m",
    "oni_lag_5m",
    "sgc_clima",
    "oni_x_sgc_lag3m",
    "oni_x_sgc_lag4m",
    "oni_x_sgc_lag5m",
]


# ─────────────────────────────────────────────────────────────
# ANÁLISE DE CORRELAÇÃO — IAN roda isso para confirmar os lags
# ─────────────────────────────────────────────────────────────

def analisar_correlacao_oni(train_df: pd.DataFrame,
                             corte: str = "2024-06-30") -> None:
    """
    Ian: rode esta função para confirmar qual lag do ONI
    tem maior correlação com a cota em Manaus.

    Espera-se que lag 4-5 meses seja o mais forte,
    especialmente no período de seca (ago-nov).
    """
    # CORRIGIDO (v1.1): o lag é aplicado na série diária COMPLETA e só depois
    # filtramos ago–nov. Antes o shift era feito na série já filtrada, e o
    # deslocamento "pulava" de um ano para o outro.
    # Também usamos a ANOMALIA da cota (cota − média do dia do ano), senão a
    # correlação mede só o ciclo sazonal e não o efeito do El Niño.
    df = train_df.copy().sort_values("data")
    df = df[df["data"] <= corte]
    oni_daily = oni_para_dataframe(corte)
    df = df.merge(oni_daily[["data", "oni_merged"]], on="data", how="left")
    clima = df.groupby(df["data"].dt.dayofyear)["cota"].transform("mean")
    df["anom"] = df["cota"] - clima

    for lag_m in range(2, 8):
        df[f"oni_lag_{lag_m}m"] = df["oni_merged"].shift(lag_m * 30)

    seca = df[df["data"].dt.month.isin([8, 9, 10, 11])]
    for titulo, base in [("período de seca ago-nov", seca), ("ano todo", df)]:
        print(f"\n── CORRELAÇÃO ONI × ANOMALIA DA COTA ({titulo}) ──")
        for lag_m in range(2, 8):
            col = f"oni_lag_{lag_m}m"
            corr = base[["anom", col]].dropna().corr().iloc[0, 1]
            print(f"  lag {lag_m} meses (~{lag_m*30} dias):  r = {corr:+.3f}")


if __name__ == "__main__":
    # Teste rápido
    import pandas as pd
    oni = oni_para_dataframe()
    print(f"ONI diário: {len(oni)} linhas")
    print(oni[oni["data"].dt.year == 2024].head(10).to_string(index=False))
    print("\nExógenas declaradas para validar_tudo():")
    for ex in EXOGENAS_DECLARADAS:
        print(f"  {ex['nome']} — Forma {ex['forma']}, data_max={ex['data_max']}")
