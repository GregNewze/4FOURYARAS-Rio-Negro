"""Acrescenta ao graficos.json os dados do M20, do Solimões e a tabela de RMSE. Não lê test.csv."""
import warnings; warnings.filterwarnings("ignore")
import json, numpy as np, pandas as pd
G = json.load(open("graficos.json", encoding="utf-8"))
R2 = lambda a: [None if x is None or not np.isfinite(x) else round(float(x), 2) for x in a]
D = lambda a: [pd.Timestamp(x).strftime("%Y-%m-%d") for x in a]
m20 = pd.read_pickle("previsoes_m20.pkl"); r20 = m20["anos"].set_index("ano")
m9 = pd.read_pickle("previsoes_backtest.pkl")["todas"]["M9 (rio + El Niño + Atlântico)"]; r9 = m9["_anos"].set_index("ano")
v0 = pd.read_csv("dados_reais/v0_colega_previsoes_backtest.csv", parse_dates=["data"])
rr = lambda a, b: float(np.sqrt(np.mean((np.asarray(a) - np.asarray(b))**2)))
def partes(y, p, d):
    on = pd.to_datetime(pd.Series(d)).dt.month.isin([10, 11]).values
    return dict(rmse_on=rr(y[on], p[on]), rmse_jd=rr(y, p), err_min=abs(p.min()-y.min()),
                nota=.6*rr(y[on], p[on]) + .25*rr(y, p) + .15*abs(p.min()-y.min()))
# Tabela de RMSE: média dos anos, 1990–2023 e 2005–2023 (para comparar com o V0 do pacote)
tab = {}
for nome, get in [("Média histórica", lambda a: (m20["prev"][a]["y"], m20["prev"][a]["clima"], m20["prev"][a]["data"])),
                  ("M9", lambda a: (m9[a]["y"], m9[a]["q50"], m9[a]["data"])),
                  ("M20", lambda a: (m20["prev"][a]["y"], m20["prev"][a]["q50"], m20["prev"][a]["data"]))]:
    P = pd.DataFrame([dict(ano=a, **partes(*get(a))) for a in range(1990, 2024)]).set_index("ano")
    tab[nome] = {"1990": P.mean().to_dict(), "2005": P.loc[2005:].mean().to_dict(), "secas": P.loc[[1997, 2005, 2010, 2023]].mean().to_dict()}
P = pd.DataFrame([dict(ano=a, **partes(g.real.values, g.pred.values, g.data)) for a, g in v0.groupby("ano_teste")]).set_index("ano")
tab["V0 (pacote do colega)"] = {"2005": P.mean().to_dict(), "secas": P.loc[[2005, 2010, 2023]].mean().to_dict()}
G["rmse_tab"] = tab
G["m20"] = json.load(open("resultados_m20.json", encoding="utf-8"))
G["m20"]["rmse_on_2023"], G["m20"]["rmse_jd_2023"] = float(r20.loc[2023, "rmse_on"]), float(r20.loc[2023, "rmse_jd"])
G["conta_2023_m20"] = dict(rmse_on=float(r20.loc[2023, "rmse_on"]), rmse_jd=float(r20.loc[2023, "rmse_jd"]),
                           err_min=float(r20.loc[2023, "err_min"]), nota=float(r20.loc[2023, "nota"]),
                           min_prev=float(r20.loc[2023, "min_prev"]), clima=float(r20.loc[2023, "nota_clima"]))
# Validação ano a ano: média histórica × M9 × M20
G["anos20"] = dict(ano=list(range(1990, 2024)), clima=R2(r20.nota_clima), m9=R2(r9.loc[1990:2023, "nota"]), m20=R2(r20.nota),
                   min_real=R2(r20.min_real))
# Secas: real, média, M9, M20
G["secas20"] = {a: dict(x=D(m20["prev"][a]["data"]), real=R2(m20["prev"][a]["y"]), clima=R2(m20["prev"][a]["clima"]),
                        m9=R2(m9[a]["q50"]), m20=R2(m20["prev"][a]["q50"])) for a in (1997, 2005, 2010, 2023)}
# 2024: M20 + faixa calibrada, M9 para comparação
sub9 = pd.read_csv("submission_M9.csv"); s20 = pd.read_csv("submission_M20_conjunto.csv")
G["p2024_20"] = dict(x=s20.data.tolist(), m20=R2(s20.cota), lo=R2(s20.cota_q10), hi=R2(s20.cota_q90), m9=R2(sub9.cota),
                     clima=G["p2024"]["clima"], obs_x=G["p2024"]["obs_x"], obs_y=G["p2024"]["obs_y"])
# Rios em 2024 (jan–jun) contra o normal 1979–2023: Solimões (Manacapuru) × Rio Negro (Barcelos)
ler = lambda f: pd.read_csv(f"dados_reais/hidroweb/{f}", parse_dates=["data"]).set_index("data")["valor"]
G["rios2024"] = {}
for k, f, nome in [("sol", "cota_14100000.csv", "Solimões em Manacapuru"), ("tab", "cota_10100000.csv", "Solimões em Tabatinga"),
                   ("bar", "cota_14480002.csv", "Rio Negro em Barcelos"), ("bv", "cota_14620000.csv", "Rio Branco em Boa Vista")]:
    s = ler(f); h = s["1979":"2023"]; doy = h.groupby(h.index.dayofyear)
    a24 = s["2024-01-01":"2024-06-30"]; d = a24.index.dayofyear
    G["rios2024"][k] = dict(nome=nome, x=D(a24.index), y=R2(a24.values), med=R2(doy.mean().reindex(d).values),
                            p10=R2(doy.quantile(.1).reindex(d).values), p90=R2(doy.quantile(.9).reindex(d).values))
pp = pd.read_pickle("previsoes_solimoes.pkl")["t24"].iloc[0]
G["pistas_2024_todas"] = {k: float(pp[k]) for k in ["anom_jun30", "queda_jun", "oni_djf", "tna_mam", "mont_anom", "mont_queda",
                                                    "chuva_sem1", "chuva_mj", "sol_anom", "tab_anom", "represa_anom", "branco_anom"]}
# Peso de cada pista no M20 (participação no ganho, média das 5 versões, sem o horizonte)
import lightgbm as lgb, config
_b = pd.read_pickle("previsoes_solimoes.pkl")["base"]; _b = _b[_b.ano >= config.TREINO_INICIO_M20]
_M15 = ["anom_jun30", "queda_jun", "queda_15d", "pico_ano", "anom_pico", "oni_djf", "oni_mam", "oni_tend", "tna_mam"]
_MEMB = [_M15, _M15 + ["sol_anom", "tab_anom", "sol_queda"], _M15 + ["represa_anom"],
         _M15 + ["sol_anom", "tab_anom", "sol_queda", "represa_anom"], _M15 + ["branco_anom"]]
_imp = {}
for _c in _MEMB:
    _m = lgb.LGBMRegressor(objective="quantile", alpha=.5, n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=40,
                           verbose=-1, random_state=42, importance_type="gain").fit(_b[_c + ["h"]], _b.alvo)
    _g = pd.Series(_m.feature_importances_, index=_c + ["h"]).drop("h"); _g = _g / _g.sum()
    for k, v in _g.items(): _imp[k] = _imp.get(k, 0) + v / len(_MEMB)
_NOMES = {"anom_jun30": "Rio em Manaus fora do normal", "tna_mam": "Atlântico Norte", "queda_jun": "Rio já caindo em junho",
          "oni_mam": "El Niño agora (mar–mai)", "pico_ano": "Tamanho da cheia", "queda_15d": "Ritmo dos últimos 15 dias",
          "tab_anom": "Solimões em Tabatinga", "oni_tend": "El Niño esfriando?", "oni_djf": "El Niño do verão",
          "represa_anom": "Represamento", "branco_anom": "Rio Branco", "sol_anom": "Solimões em Manacapuru",
          "anom_pico": "Cheia comparada ao normal", "sol_queda": "Solimões já caindo?"}
G["pesos"] = {_NOMES[k]: round(v * 100, 1) for k, v in sorted(_imp.items(), key=lambda x: -x[1])}
print("Pesos:", G["pesos"])
json.dump(G, open("graficos.json", "w", encoding="utf-8"), default=float)
for k, v in tab.items(): print(k, {p: {m: round(x, 2) for m, x in d.items()} for p, d in v.items()})
print(G["conta_2023_m20"])
