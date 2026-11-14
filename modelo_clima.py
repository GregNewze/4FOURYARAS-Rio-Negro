"""
M8/M9 — modelo direto + pistas de clima com DADOS REAIS (dados_reais.py).
Mesmo esquema do M5 (prevê a anomalia de cada dia a partir de 30/06), só muda o conjunto de pistas.
Não lê test.csv. Rodar: python modelo_clima.py  → resultados_clima.json + submissões
"""
import warnings; warnings.filterwarnings("ignore")
import json, numpy as np, pandas as pd, lightgbm as lgb
from dados_reais import features_clima
import config
ANO = config.ANO

tr = pd.read_csv("train.csv", parse_dates=["data"]).sort_values("data")
s = tr.set_index("data")["cota"].asfreq("D").interpolate(limit=10)

RIO = ["anom_jun30", "queda_jun", "queda_15d", "pico_ano", "anom_pico"]
CONJUNTOS = {
    "M5 (só rio)":            RIO,
    "M8 (rio + El Niño)":     RIO + ["oni_djf", "oni_mam", "oni_tend"],
    "M9 (rio + El Niño + Atlântico)": RIO + ["oni_djf", "oni_mam", "oni_tend", "tna_mam"],
    "M10 (rio + Atlântico)":  RIO + ["tna_mam"],
}

def clima_ate(ano):
    b = s[(s.index.year < ano) & (s.index.year >= ano - 40)]
    return b.groupby(b.index.dayofyear).mean().rolling(7, center=True, min_periods=1).mean()

def pistas_rio(ano, c):
    j30 = pd.Timestamp(ano, 6, 30); v = lambda d: s.get(pd.Timestamp(d), np.nan)
    pico = s[pd.Timestamp(ano, 3, 1):j30]
    return dict(anom_jun30=v(j30) - c[j30.dayofyear], queda_jun=v(j30) - v(f"{ano}-05-31"),
                queda_15d=v(j30) - v(f"{ano}-06-15"), pico_ano=pico.max(),
                anom_pico=pico.max() - c[pico.idxmax().dayofyear])

def tabela(anos):
    rows = []
    for a in anos:
        c = clima_ate(a); f = {**pistas_rio(a, c), **features_clima(a)}
        for d in pd.date_range(f"{a}-07-01", f"{a}-12-31"):
            rows.append(dict(f, ano=a, h=(d - pd.Timestamp(a, 6, 30)).days, data=d,
                             clima=c[d.dayofyear], cota=s.get(d, np.nan)))
    t = pd.DataFrame(rows); t["alvo"] = t.cota - t.clima
    return t

def ajustar(df, cols, q=0.5):
    return lgb.LGBMRegressor(objective="quantile", alpha=q, n_estimators=300, learning_rate=0.03,
                             num_leaves=15, min_child_samples=40, verbose=-1, random_state=42).fit(df[cols], df.alvo)

def partes(y, p, d):
    on = d.dt.month.isin([10, 11]).values
    r_on, r_jd = np.sqrt(np.mean((y[on]-p[on])**2)), np.sqrt(np.mean((y-p)**2))
    e = abs(p.min()-y.min())
    return dict(nota=.6*r_on+.25*r_jd+.15*e, rmse_on=r_on, rmse_jd=r_jd, err_min=e)

# Anos com cota completa e ONI disponível (ONI começa em 1950; DJF do ano exige ≥1951)
anos = [a for a in range(1951, ANO) if s[f"{a}-03-01":f"{a}-12-31"].notna().mean() > 0.95]
base = tabela(anos).dropna(subset=["alvo"])
teste = [a for a in anos if a >= config.TESTE_INICIO]

res, prev_secas, todas = {}, {}, {}
for nome, cols in CONJUNTOS.items():
    cols = cols + ["h"]
    linhas = []
    for a in teste:
        trn, tst = base[base.ano != a], base[base.ano == a].reset_index(drop=True)
        P = {q: tst.clima.values + ajustar(trn, cols, q).predict(tst[cols]) for q in (.1, .5, .9)}
        y = tst.cota.values
        linhas.append(dict(ano=a, min_real=y.min(), min_prev=P[.5].min(), **partes(y, P[.5], tst.data),
                           nota_clima=partes(y, tst.clima.values, tst.data)["nota"],
                           abaixo_q10=np.mean(y < np.minimum(P[.1], P[.5]))))
        if a in (1997, 2005, 2010, 2023): prev_secas.setdefault(nome, {})[a] = (tst.data, P[.5], y, tst.clima.values)
        todas.setdefault(nome, {})[a] = dict(data=tst.data.values, q50=P[.5], y=y, clima=tst.clima.values)
    r = pd.DataFrame(linhas); seca = r[r.min_real < 15]
    todas[nome]['_anos'] = r
    res[nome] = dict(nota=r.nota.mean(), mediana=r.nota.median(), rmse_on=r.rmse_on.mean(),
                     err_min=r.err_min.mean(), ganha_clima=(r.nota < r.nota_clima).mean()*100,
                     nota_secas=seca.nota.mean(), err_min_secas=seca.err_min.mean(),
                     abaixo_q10=r.abaixo_q10.mean(),
                     secas={int(x.ano): round(x.min_prev, 2) for x in seca.itertuples()},
                     cols=cols)

print(f"{'Modelo':34s} {'Nota':>6s} {'Med.':>6s} {'RMSE ON':>8s} {'Erro mín':>9s} {'Ganha':>6s} {'Nota secas':>11s}")
for k, v in res.items():
    print(f"{k:34s} {v['nota']:6.3f} {v['mediana']:6.3f} {v['rmse_on']:8.2f} {v['err_min']:9.2f} {v['ganha_clima']:5.0f}% {v['nota_secas']:11.2f}")
print("\nMínimo previsto nas secas (real: 1997 14.34 · 2005 14.75 · 2010 13.63 · 2023 12.70):")
for k, v in res.items(): print(f"  {k:34s} {v['secas']}")

# Previsão 2024 para cada conjunto (treino com todos os anos até 2023)
t24 = tabela([ANO])
print("\nPistas em 30/06/2024:", {k: round(float(t24[k].iloc[0]), 2) for k in RIO + ["oni_djf", "oni_mam", "oni_tend", "tna_mam"]})
for nome, cols in CONJUNTOS.items():
    cols = cols + ["h"]
    P = {q: t24.clima.values + ajustar(base, cols, q).predict(t24[cols]) for q in (.1, .5, .9)}
    P[.1], P[.9] = np.minimum(P[.1], P[.5]), np.maximum(P[.9], P[.5])
    res[nome]["min_2024"] = float(P[.5].min()); res[nome]["q10_min_2024"] = float(P[.1].min())
    res[nome]["data_min_2024"] = str(t24.data[P[.5].argmin()].date())
    out = t24.data.dt.month.values == 10
    res[nome]["bonus_2024"] = bool(np.mean(P[.1][out] < 14) >= .10)
    tag = nome.split()[0]
    pd.DataFrame({"data": t24.data.dt.strftime("%Y-%m-%d"), "cota": P[.5].round(2),
                  "cota_q10": P[.1].round(2), "cota_q90": P[.9].round(2)}).to_csv(f"submission_{tag}.csv", index=False)
    print(f"  {nome:34s} mín q50 = {P[.5].min():.2f} m em {res[nome]['data_min_2024']} · mín q10 = {P[.1].min():.2f} m · bônus: {res[nome]['bonus_2024']}")

json.dump(res, open("resultados_clima.json", "w", encoding="utf-8"), indent=1, default=float)
pd.to_pickle(dict(todas=todas, t24=t24, base=base), "previsoes_backtest.pkl")
