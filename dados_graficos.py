"""Prepara os dados dos gráficos interativos (graficos.json) e a submissão calibrada do M9.
Não lê test.csv. Depende de: modelo_clima.py (previsoes_backtest.pkl), dados_reais.py."""
import warnings; warnings.filterwarnings("ignore")
import json, numpy as np, pandas as pd
from statsmodels.tsa.seasonal import seasonal_decompose
from dados_reais import oni_mensal, tna_mensal, features_clima

R2 = lambda a: [None if (x is None or (isinstance(x, float) and np.isnan(x))) else round(float(x), 2) for x in a]
D = lambda a: [pd.Timestamp(x).strftime("%Y-%m-%d") for x in a]
tr = pd.read_csv("train.csv", parse_dates=["data"]).sort_values("data")
s = tr.set_index("data")["cota"]
pk = pd.read_pickle("previsoes_backtest.pkl"); todas, t24 = pk["todas"], pk["t24"]
M5, M9 = "M5 (só rio)", "M9 (rio + El Niño + Atlântico)"
G = {}

# ── A. série histórica + ONI oficial ──
h = s["1997-01-01":"2024-06-30"]
oni = oni_mensal(); oni = oni[(oni.data >= "1997-01-01")]
fases, atual, ini = [], None, None
for d, v in zip(oni.data, oni.oni):
    f = "el" if v >= .5 else "la" if v <= -.5 else None
    if f != atual:
        if atual: fases.append([ini, d.strftime("%Y-%m-%d"), atual])
        atual, ini = f, d.strftime("%Y-%m-%d")
if atual: fases.append([ini, "2024-06-30", atual])
G["serie"] = dict(x=D(h.index), y=R2(h.values), oni_x=D(oni.data), oni_y=R2(oni.oni), fases=fases)

# ── B. decomposição ──
dd = s["1997-07-01":"2023-06-16"].asfreq("D").interpolate()
dec = seasonal_decompose(dd, model="additive", period=365, extrapolate_trend="freq")
G["decomp"] = dict(x=D(dd.index), orig=R2(dd.values), tend=R2(dec.trend.values),
                   saz=R2(dec.seasonal.values), ruido=R2(dec.resid.values),
                   var_saz=float(dec.seasonal.var()/dd.var()), var_tend=float(dec.trend.var()/dd.var()),
                   var_ruido=float(dec.resid.var()/dd.var()))

# ── C. a cola, reproduzida em 2023 ──
import previsao_honesta as ph
from hackathon_rio_negro import build_features, FEATURE_COLS_UNIV
feat = build_features(tr[tr.data <= "2023-06-30"])
m = ph.treinar(feat, FEATURE_COLS_UNIV, "2023-06-30", 0.5)
d23 = pd.date_range("2023-07-01", "2023-12-31")
f23 = build_features(tr[tr.data <= "2023-12-31"]).set_index("data").loc[d23]
clima23 = tr[tr.data.dt.year < 2023].groupby(tr.data.dt.dayofyear)["cota"].mean().to_dict()
p_hon = ph.prever_recursivo(m, s[:"2023-06-30"], d23, FEATURE_COLS_UNIV, clima23, None)
G["cola"] = dict(x=D(d23), real=R2(f23.cota.values), com=R2(m.predict(f23[FEATURE_COLS_UNIV])), sem=R2(p_hon))

def nota(y, p, d):
    d = pd.to_datetime(pd.Series(d)); on = d.dt.month.isin([10, 11]).values
    a, b, c = np.sqrt(np.mean((y[on]-p[on])**2)), np.sqrt(np.mean((y-p)**2)), abs(p.min()-y.min())
    return dict(nota=.6*a+.25*b+.15*c, rmse_on=a, rmse_jd=b, err_min=c)
G["cola"]["nota_com"] = nota(np.array(G["cola"]["real"]), np.array(G["cola"]["com"]), d23)["nota"]
G["cola"]["nota_sem"] = nota(np.array(G["cola"]["real"]), np.array(G["cola"]["sem"]), d23)["nota"]

# ── D. validação ano a ano ──
r5, r9 = todas[M5]["_anos"].set_index("ano"), todas[M9]["_anos"].set_index("ano")
G["anos"] = dict(ano=[int(a) for a in r9.index], clima=R2(r9.nota_clima), m5=R2(r5.nota), m9=R2(r9.nota),
                 min_real=R2(r9.min_real))
G["conta_2023"] = {k: float(v) for k, v in nota(todas[M9][2023]["y"], todas[M9][2023]["q50"], todas[M9][2023]["data"]).items()}
G["conta_2023"]["min_prev"] = float(todas[M9][2023]["q50"].min())
G["conta_2023"]["clima"] = float(r9.loc[2023, "nota_clima"])

# ── Calibração da faixa do M9 pelo erro real do teste (por horizonte, ±15 dias) ──
anos_t = [a for a in todas[M9] if a != "_anos"]
res = {a: todas[M9][a]["y"] - todas[M9][a]["q50"] for a in anos_t}
H = 184
def quantis(excluir=None):
    lo, hi = np.zeros(H), np.zeros(H)
    for i in range(H):
        j = slice(max(0, i-15), min(H, i+16))
        pool = np.concatenate([res[a][j] for a in anos_t if a != excluir])
        lo[i], hi[i] = np.quantile(pool, .10), np.quantile(pool, .90)
    return lo, hi
cob, bonus, cob_seca = [], 0, []
for a in anos_t:                                    # testa a calibração também deixando o ano de fora
    lo, hi = quantis(excluir=a); q = todas[M9][a]["q50"]; y = todas[M9][a]["y"]
    dentro = np.mean((y >= q+lo) & (y <= q+hi)); cob.append(dentro)
    if y.min() < 15: cob_seca.append(dentro)
    out = pd.to_datetime(todas[M9][a]["data"]).month == 10
    bonus += np.mean((q+lo)[out] < 14) >= .10
G["calib"] = dict(cobertura=float(np.mean(cob)), cobertura_secas=float(np.mean(cob_seca)), bonus_anos=int(bonus), n=len(anos_t))
LO, HI = quantis()

# ── E. secas históricas ──
G["secas"] = {}
for a in (1997, 2005, 2010, 2023):
    v5, v9 = todas[M5][a], todas[M9][a]
    G["secas"][a] = dict(x=D(v9["data"]), real=R2(v9["y"]), clima=R2(v9["clima"]), m5=R2(v5["q50"]), m9=R2(v9["q50"]))

# ── F. clima × mínimo do ano ──
pts = []
for a in range(1951, 2024):
    seg = s[f"{a}-07-01":f"{a}-12-31"]
    if seg.notna().mean() < .9: continue
    f = features_clima(a); pts.append(dict(ano=a, minimo=float(seg.min()), tna=f["tna_mam"], oni=f["oni_djf"]))
pts = pd.DataFrame(pts).dropna()
G["clima_min"] = dict(ano=pts.ano.tolist(), minimo=R2(pts.minimo), tna=R2(pts.tna), oni=R2(pts.oni),
                      r_tna=float(pts[["tna", "minimo"]].corr().iloc[0, 1]), r_oni=float(pts[["oni", "minimo"]].corr().iloc[0, 1]))
f24 = features_clima(2024); G["clima_min"]["tna_2024"], G["clima_min"]["oni_2024"] = f24["tna_mam"], f24["oni_djf"]

# ── G. previsão 2024 ──
sub5 = pd.read_csv("submission_M5.csv"); sub9 = pd.read_csv("submission_M9.csv")
q9 = sub9.cota.values; lo9, hi9 = q9 + LO, q9 + HI
obs = s["2024-01-01":"2024-06-30"]
out24 = pd.to_datetime(sub9.data).dt.month.values == 10
G["p2024"] = dict(obs_x=D(obs.index), obs_y=R2(obs.values), x=sub9.data.tolist(), clima=R2(t24.clima.values),
                  m5=R2(sub5.cota), m9=R2(q9), m9_lo=R2(lo9), m9_hi=R2(hi9),
                  min_m9=float(q9.min()), data_min_m9=sub9.data[q9.argmin()], min_m5=float(sub5.cota.min()),
                  min_lo=float(lo9.min()), bonus=bool(np.mean(lo9[out24] < 14) >= .10),
                  pct_out_abaixo14=float(np.mean(lo9[out24] < 14)))
pd.DataFrame({"data": sub9.data, "cota": q9.round(2), "cota_q10": lo9.round(2), "cota_q90": hi9.round(2)}).to_csv("submission_M9_calibrado.csv", index=False)

# ── resumo das métricas ──
import json as _j
rc = _j.load(open("resultados_clima.json", encoding="utf-8"))
G["metricas"] = {k: {kk: rc[k][kk] for kk in ("nota", "mediana", "rmse_on", "err_min", "ganha_clima", "nota_secas")} for k in (M5, M9)}
G["metricas"]["clima"] = float(np.mean(r9.nota_clima))
G["pistas_2024"] = {k: float(t24[k].iloc[0]) for k in ["anom_jun30", "queda_jun", "queda_15d", "pico_ano", "anom_pico", "oni_djf", "oni_mam", "oni_tend", "tna_mam"]}
json.dump(G, open("graficos.json", "w", encoding="utf-8"), default=float)
print("calibração:", G["calib"]); print("2024:", {k: G["p2024"][k] for k in ("min_m9", "data_min_m9", "min_lo", "bonus", "pct_out_abaixo14")})
print("conta 2023:", G["conta_2023"]); print("r(TNA,mín) =", round(G["clima_min"]["r_tna"], 2), " r(ONI,mín) =", round(G["clima_min"]["r_oni"], 2))
print("variância:", round(G["decomp"]["var_saz"], 3), round(G["decomp"]["var_tend"], 3), round(G["decomp"]["var_ruido"], 3))
