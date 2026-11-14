"""M15 = M9 (rio + El Niño + Atlântico) treinado só com anos de 1979 em diante + faixa calibrada pelo erro do teste.
Usa previsoes_montante.pkl (gerado por modelo_montante.py). Não lê test.csv."""
import warnings; warnings.filterwarnings("ignore")
import json, numpy as np, pandas as pd, lightgbm as lgb
import config
pk = pd.read_pickle("previsoes_montante.pkl"); base, t24 = pk["base"], pk["t24"]
COLS = ["anom_jun30", "queda_jun", "queda_15d", "pico_ano", "anom_pico", "oni_djf", "oni_mam", "oni_tend", "tna_mam", "h"]
INI = config.TREINO_INICIO_M20
b = base[base.ano >= INI]
def ajustar(df, q=.5):
    return lgb.LGBMRegressor(objective="quantile", alpha=q, n_estimators=300, learning_rate=0.03, num_leaves=15,
                             min_child_samples=40, verbose=-1, random_state=42).fit(df[COLS], df.alvo)
r = lambda a, c: np.sqrt(np.mean((a-c)**2))
def partes(y, p, d):
    on = d.dt.month.isin([10, 11]).values
    return dict(nota=.6*r(y[on], p[on]) + .25*r(y, p) + .15*abs(p.min()-y.min()), rmse_on=r(y[on], p[on]), rmse_jd=r(y, p), err_min=abs(p.min()-y.min()))
prev, linhas = {}, []
for a in range(config.TESTE_INICIO, config.ANO):
    trn, tst = b[b.ano != a], b[b.ano == a].reset_index(drop=True)
    q = tst.clima.values + ajustar(trn).predict(tst[COLS]); y = tst.cota.values
    prev[a] = dict(data=tst.data.values, q50=q, y=y, clima=tst.clima.values)
    linhas.append(dict(ano=a, min_real=y.min(), min_prev=q.min(), **partes(y, q, tst.data), nota_clima=partes(y, tst.clima.values, tst.data)["nota"]))
R = pd.DataFrame(linhas)
# Calibração da faixa pelo erro real do teste (±15 dias de horizonte), conferida deixando o ano de fora
res = {a: prev[a]["y"] - prev[a]["q50"] for a in prev}; H = 184
def quantis(excl=None):
    lo, hi = np.zeros(H), np.zeros(H)
    for i in range(H):
        j = slice(max(0, i-15), min(H, i+16)); pool = np.concatenate([res[a][j] for a in res if a != excl])
        lo[i], hi[i] = np.quantile(pool, .10), np.quantile(pool, .90)
    return lo, hi
cob, cob_s, bon = [], [], 0
for a in prev:
    lo, hi = quantis(a); q, y = prev[a]["q50"], prev[a]["y"]; d = np.mean((y >= q+lo) & (y <= q+hi)); cob.append(d)
    if y.min() < 15: cob_s.append(d)
    out = pd.to_datetime(prev[a]["data"]).month == 10; bon += np.mean((q+lo)[out] < 14) >= .10
LO, HI = quantis()
q24 = t24.clima.values + ajustar(b).predict(t24[COLS]); lo24, hi24 = q24 + LO, q24 + HI
out = t24.data.dt.month.values == 10
pd.DataFrame({"data": t24.data.dt.strftime("%Y-%m-%d"), "cota": q24.round(2), "cota_q10": lo24.round(2), "cota_q90": hi24.round(2)}).to_csv("submission_M15_calibrado.csv", index=False)
seca = R[R.min_real < 15]
out_res = dict(nota=R.nota.mean(), mediana=R.nota.median(), ganha=(R.nota < R.nota_clima).mean()*100, nota_secas=seca.nota.mean(),
               err_min_secas=seca.err_min.mean(), nota_2005_23=R[R.ano >= 2005].nota.mean(), cobertura=float(np.mean(cob)),
               cobertura_secas=float(np.mean(cob_s)), bonus_anos=int(bon), min_2024=float(q24.min()),
               data_min_2024=str(t24.data[q24.argmin()].date()), q10_min_2024=float(lo24.min()),
               pct_out_q10_abaixo14=float(np.mean(lo24[out] < 14)), secas={int(x.ano): round(x.min_prev, 2) for x in seca.itertuples()})
json.dump(out_res, open("resultados_m15.json", "w", encoding="utf-8"), indent=1, default=float)
pd.to_pickle(dict(prev=prev, anos=R, lo=LO, hi=HI), "previsoes_m15.pkl")
for k, v in out_res.items(): print(f"{k:22s} {v if isinstance(v, (dict, str)) else round(v, 3)}")
s = pd.read_csv("submission_M15_calibrado.csv"); print(f"\nsubmission_M15_calibrado.csv: {len(s)} linhas, NaN: {int(s.isna().sum().sum())}, {s.data.iloc[0]} → {s.data.iloc[-1]}")
