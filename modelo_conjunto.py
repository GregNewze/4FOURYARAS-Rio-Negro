"""M20 = média dos 5 modelos físicos (M15, M16 Solimões, M17 represamento, M18 Solimões+represamento, M19 Rio Branco).
Nenhum é escolhido pelo teste: todos entram com o mesmo peso. Faixa calibrada pelo erro do teste. Não lê test.csv."""
import warnings; warnings.filterwarnings("ignore")
import json, numpy as np, pandas as pd, lightgbm as lgb
import config
pk = pd.read_pickle("previsoes_solimoes.pkl"); base, t24 = pk["base"], pk["t24"]
M15 = ["anom_jun30", "queda_jun", "queda_15d", "pico_ano", "anom_pico", "oni_djf", "oni_mam", "oni_tend", "tna_mam"]
MEMBROS = [M15, M15 + ["sol_anom", "tab_anom", "sol_queda"], M15 + ["represa_anom"],
           M15 + ["sol_anom", "tab_anom", "sol_queda", "represa_anom"], M15 + ["branco_anom"]]
b = base[base.ano >= config.TREINO_INICIO_M20]
def ajustar(df, cols):
    return lgb.LGBMRegressor(objective="quantile", alpha=.5, n_estimators=300, learning_rate=0.03, num_leaves=15,
                             min_child_samples=40, verbose=-1, random_state=42).fit(df[cols + ["h"]], df.alvo)
def prever(trn, tst): return tst.clima.values + np.mean([ajustar(trn, c).predict(tst[c + ["h"]]) for c in MEMBROS], axis=0)
r_ = lambda a, c: np.sqrt(np.mean((a-c)**2))
def partes(y, p, d):
    on = d.dt.month.isin([10, 11]).values
    return dict(nota=.6*r_(y[on], p[on]) + .25*r_(y, p) + .15*abs(p.min()-y.min()), rmse_on=r_(y[on], p[on]), rmse_jd=r_(y, p), err_min=abs(p.min()-y.min()))
prev, linhas = {}, []
for a in range(config.TESTE_INICIO, config.ANO):
    trn, tst = b[b.ano != a], b[b.ano == a].reset_index(drop=True)
    q = prever(trn, tst); y = tst.cota.values
    prev[a] = dict(data=tst.data.values, q50=q, y=y, clima=tst.clima.values)
    linhas.append(dict(ano=a, min_real=y.min(), min_prev=q.min(), **partes(y, q, tst.data), nota_clima=partes(y, tst.clima.values, tst.data)["nota"]))
R = pd.DataFrame(linhas); seca = R[R.min_real < 15]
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
    bon += np.mean((q+lo)[pd.to_datetime(prev[a]["data"]).month == 10] < 14) >= .10
LO, HI = quantis()
q24 = prever(b, t24); lo24, hi24 = q24 + LO, q24 + HI; out = t24.data.dt.month.values == 10
pd.DataFrame({"data": t24.data.dt.strftime("%Y-%m-%d"), "cota": q24.round(2), "cota_q10": lo24.round(2), "cota_q90": hi24.round(2)}).to_csv("submission_M20_conjunto.csv", index=False)
o = dict(nota=R.nota.mean(), mediana=R.nota.median(), ganha=(R.nota < R.nota_clima).mean()*100, nota_secas=seca.nota.mean(),
         nota_2005_23=R[R.ano >= 2005].nota.mean(), rmse_on=R.rmse_on.mean(), err_min=R.err_min.mean(),
         cobertura=float(np.mean(cob)), cobertura_secas=float(np.mean(cob_s)), bonus_anos=int(bon),
         min_2024=float(q24.min()), data_min_2024=str(t24.data[q24.argmin()].date()), q10_min_2024=float(lo24.min()),
         pct_out_q10_abaixo14=float(np.mean(lo24[out] < 14)), secas={int(x.ano): round(x.min_prev, 2) for x in seca.itertuples()})
json.dump(o, open("resultados_m20.json", "w", encoding="utf-8"), indent=1, default=float)
pd.to_pickle(dict(prev=prev, anos=R, lo=LO, hi=HI, q24=q24, lo24=lo24, hi24=hi24, t24=t24), "previsoes_m20.pkl")
for k, v in o.items(): print(f"{k:22s} {v if isinstance(v, (dict, str)) else round(v, 3)}")
s = pd.read_csv("submission_M20_conjunto.csv"); print(f"\nsubmission: {len(s)} linhas, NaN {int(s.isna().sum().sum())}, {s.data.iloc[0]} → {s.data.iloc[-1]}")
