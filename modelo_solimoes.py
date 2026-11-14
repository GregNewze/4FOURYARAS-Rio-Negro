"""M16+: M15 + Solimões (Manacapuru 14100000, Tabatinga 10100000), represamento e Rio Branco (Boa Vista 14620000).
Todas as pistas medidas até 30/06; o "normal" usa só anos anteriores. Treino 1979+, teste deixa-um-ano-fora 1990–2023."""
import warnings; warnings.filterwarnings("ignore")
import json, numpy as np, pandas as pd, lightgbm as lgb
import config
D = "dados_reais/hidroweb"
ler = lambda f: pd.read_csv(f"{D}/{f}", parse_dates=["data"]).set_index("data")["valor"].asfreq("D")
MAN = pd.read_csv("train.csv", parse_dates=["data"]).set_index("data")["cota"].asfreq("D")
MCP, TAB, BV = ler("cota_14100000.csv"), ler("cota_10100000.csv"), ler("cota_14620000.csv")
pk = pd.read_pickle("previsoes_montante.pkl"); base, t24 = pk["base"], pk["t24"]

def jan(s, a, m1=6, d1=24, m2=6, d2=30): return s[pd.Timestamp(a, m1, d1):pd.Timestamp(a, m2, d2)].mean()
def anom(s, a):
    atual = jan(s, a); prev = [v for v in (jan(s, x) for x in range(a - 40, a)) if np.isfinite(v)]
    return atual - np.mean(prev) if np.isfinite(atual) and len(prev) >= 5 else np.nan
DIF = (MCP - MAN)                                  # força do represamento (zeros diferentes: só a anomalia importa)
def pistas(a):
    return dict(sol_anom=anom(MCP, a), tab_anom=anom(TAB, a), sol_queda=jan(MCP, a) - jan(MCP, a, 5, 25, 5, 31),
                represa_anom=anom(DIF, a), branco_anom=anom(BV, a))
def acrescentar(t):
    return t.merge(pd.DataFrame([dict(ano=a, **pistas(a)) for a in t.ano.unique()]), on="ano", how="left")
base, t24 = acrescentar(base), acrescentar(t24)
NOV = ["sol_anom", "tab_anom", "sol_queda", "represa_anom", "branco_anom"]
print("Pistas em 30/06/2024:", {k: round(float(t24[k].iloc[0]), 2) for k in NOV})
anu = base.drop_duplicates("ano").set_index("ano"); mins = base.groupby("ano").cota.min()
print("Correlação com o mínimo do rio em Manaus (jul–dez), 1979–2023:")
for k in NOV + ["tna_mam", "anom_jun30"]:
    j = pd.concat([anu[k], mins], axis=1).loc[1979:].dropna(); print(f"  {k:13s} r = {j.corr().iloc[0,1]:+.2f} (n={len(j)})")

M15 = ["anom_jun30", "queda_jun", "queda_15d", "pico_ano", "anom_pico", "oni_djf", "oni_mam", "oni_tend", "tna_mam"]
V = {"M15 (base atual)": M15,
     "M16 = M15 + Solimões": M15 + ["sol_anom", "tab_anom", "sol_queda"],
     "M17 = M15 + represamento": M15 + ["represa_anom"],
     "M18 = M15 + Solimões + represamento": M15 + ["sol_anom", "tab_anom", "sol_queda", "represa_anom"],
     "M19 = M15 + Rio Branco": M15 + ["branco_anom"]}
b = base[base.ano >= config.TREINO_INICIO_M20]
def ajustar(df, cols, q=.5):
    return lgb.LGBMRegressor(objective="quantile", alpha=q, n_estimators=300, learning_rate=0.03, num_leaves=15,
                             min_child_samples=40, verbose=-1, random_state=42).fit(df[cols], df.alvo)
r_ = lambda a, c: np.sqrt(np.mean((a-c)**2))
def nota(y, p, d):
    on = d.dt.month.isin([10, 11]).values; return .6*r_(y[on], p[on]) + .25*r_(y, p) + .15*abs(p.min()-y.min())
res = {}
print(f"\n{'Modelo':38s} {'Nota':>6s} {'Secas':>6s} {'Ganha':>6s}   mínimos nas secas (real 14,34 · 14,75 · 13,63 · 12,70)   mín 2024")
for nome, cols in V.items():
    cols = cols + ["h"]; ns, nc, sec, sn = [], [], {}, []
    for a in range(config.TESTE_INICIO, config.ANO):
        trn, tst = b[b.ano != a], b[b.ano == a].reset_index(drop=True)
        p = tst.clima.values + ajustar(trn, cols).predict(tst[cols]); y = tst.cota.values
        n = nota(y, p, tst.data); ns.append(n); nc.append(nota(y, tst.clima.values, tst.data))
        if y.min() < 15: sec[a] = round(float(p.min()), 2); sn.append(n)
    m24 = float((t24.clima.values + ajustar(b, cols).predict(t24[cols])).min())
    res[nome] = dict(nota=float(np.mean(ns)), secas=float(np.mean(sn)), ganha=float(np.mean(np.array(ns) < np.array(nc))*100), min_secas=sec, min_2024=m24)
    print(f"{nome:38s} {np.mean(ns):6.3f} {np.mean(sn):6.2f} {res[nome]['ganha']:5.0f}%   {list(sec.values())}   {m24:.2f}")
json.dump(res, open("resultados_solimoes.json", "w", encoding="utf-8"), indent=1)
pd.to_pickle(dict(base=base, t24=t24), "previsoes_solimoes.pkl")
