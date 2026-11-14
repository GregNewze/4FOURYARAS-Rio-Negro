"""
M11–M13: M9 + rio a montante (São Gabriel, Serrinha, Barcelos) + chuva na bacia (6 estações ANA).
Dados: dados_reais/hidroweb/ (baixados com baixar_hidroweb.py, cortados em 30/06/2024).
O "normal" de cada pista usa só anos ANTERIORES ao ano previsto. Não lê test.csv.
"""
import warnings; warnings.filterwarnings("ignore")
import json, numpy as np, pandas as pd
import modelo_clima as mc          # reaproveita tabela/ajuste/teste do M9 (roda o M5–M10 ao importar)

D = "dados_reais/hidroweb"
ler = lambda f: pd.read_csv(f"{D}/{f}", parse_dates=["data"]).set_index("data")["valor"].asfreq("D")
MONT = {"sgc": ler("cota_14320001.csv"), "ser": ler("cota_14420000.csv"), "bar": ler("cota_14480002.csv")}
CHUVA = {c: ler(f"chuva_{c}.csv") for c in ["00066000", "00065001", "00063000", "00162000", "00161002", "00260006"]}

def _janela(s, a, m1, d1, m2, d2):
    return s[pd.Timestamp(a, m1, d1):pd.Timestamp(a, m2, d2)]

def pistas_montante(ano):
    anoms, quedas = [], []
    for s in MONT.values():
        atual = _janela(s, ano, 6, 24, 6, 30).mean()
        prev = [_janela(s, a, 6, 24, 6, 30).mean() for a in range(ano - 40, ano)]
        prev = [v for v in prev if np.isfinite(v)]
        if np.isfinite(atual) and len(prev) >= 5:
            anoms.append(atual - np.mean(prev))
        q = atual - _janela(s, ano, 5, 25, 5, 31).mean()
        if np.isfinite(q): quedas.append(q)
    return dict(mont_anom=np.mean(anoms) if anoms else np.nan, mont_queda=np.mean(quedas) if quedas else np.nan)

def _total(s, a, m1, m2):
    seg = s[pd.Timestamp(a, m1, 1):pd.Timestamp(a, m2, 30 if m2 in (4, 6, 9, 11) else 31)]
    n = (pd.Timestamp(a, m2, 1) + pd.offsets.MonthEnd(0) - pd.Timestamp(a, m1, 1)).days + 1
    return seg.sum() if seg.notna().sum() >= .8 * n else np.nan

def pistas_chuva(ano):
    out = {}
    for nome, (m1, m2) in {"chuva_sem1": (1, 6), "chuva_mj": (5, 6)}.items():
        rel = []
        for s in CHUVA.values():
            atual = _total(s, ano, m1, m2)
            prev = [v for v in (_total(s, a, m1, m2) for a in range(ano - 40, ano)) if np.isfinite(v)]
            if np.isfinite(atual) and len(prev) >= 5 and np.mean(prev) > 0:
                rel.append(atual / np.mean(prev) - 1)          # −0,2 = choveu 20% abaixo do normal
        out[nome] = np.mean(rel) if len(rel) >= 3 else np.nan
    return out

def acrescentar(t):
    anos = t.ano.unique()
    extra = pd.DataFrame([dict(ano=a, **pistas_montante(a), **pistas_chuva(a)) for a in anos])
    return t.merge(extra, on="ano", how="left")

base = acrescentar(mc.base)
t24 = acrescentar(mc.t24)
print("\nPistas novas em 30/06/2024:", {k: round(float(t24[k].iloc[0]), 3) for k in ["mont_anom", "mont_queda", "chuva_sem1", "chuva_mj"]})
anu = base.drop_duplicates("ano").set_index("ano")
print("Anos com pistas de montante:", int(anu.mont_anom.notna().sum()), "| com chuva:", int(anu.chuva_sem1.notna().sum()))
print("Correlação com o mínimo do rio (jul–dez), anos com dado:")
mins = base.groupby("ano").cota.min()
for k in ["mont_anom", "mont_queda", "chuva_sem1", "chuva_mj", "anom_jun30", "tna_mam"]:
    j = pd.concat([anu[k], mins], axis=1).dropna()
    print(f"  {k:12s} r = {j.corr().iloc[0, 1]:+.2f}  (n={len(j)})")

M9c = mc.CONJUNTOS["M9 (rio + El Niño + Atlântico)"]
NOVOS = {
    "M9 (rio + El Niño + Atlântico)": M9c,
    "M11 (M9 + montante)":            M9c + ["mont_anom", "mont_queda"],
    "M12 (M9 + montante + chuva)":    M9c + ["mont_anom", "mont_queda", "chuva_sem1", "chuva_mj"],
    "M13 (rio + montante + chuva)":   mc.RIO + ["mont_anom", "mont_queda", "chuva_sem1", "chuva_mj"],
}
teste = [a for a in mc.anos if a >= 1990]
res, todas = {}, {}
for nome, cols in NOVOS.items():
    cols = cols + ["h"]; linhas = []
    for a in teste:
        trn, tst = base[base.ano != a], base[base.ano == a].reset_index(drop=True)
        q50 = tst.clima.values + mc.ajustar(trn, cols, .5).predict(tst[cols]); y = tst.cota.values
        linhas.append(dict(ano=a, min_real=y.min(), min_prev=q50.min(), **mc.partes(y, q50, tst.data),
                           nota_clima=mc.partes(y, tst.clima.values, tst.data)["nota"]))
        todas.setdefault(nome, {})[a] = dict(data=tst.data.values, q50=q50, y=y, clima=tst.clima.values)
    r = pd.DataFrame(linhas); todas[nome]["_anos"] = r; seca = r[r.min_real < 15]
    r0519 = r[r.ano >= 2005]
    res[nome] = dict(nota=r.nota.mean(), mediana=r.nota.median(), ganha=(r.nota < r.nota_clima).mean()*100,
                     nota_secas=seca.nota.mean(), err_min_secas=seca.err_min.mean(), nota_2005_23=r0519.nota.mean(),
                     secas={int(x.ano): round(x.min_prev, 2) for x in seca.itertuples()})
    P = {q: t24.clima.values + mc.ajustar(base, cols, q).predict(t24[cols]) for q in (.1, .5, .9)}
    res[nome]["min_2024"] = float(P[.5].min()); res[nome]["data_min_2024"] = str(t24.data[P[.5].argmin()].date())
    pd.DataFrame({"data": t24.data.dt.strftime("%Y-%m-%d"), "cota": P[.5].round(2)}).to_csv(f"submission_{nome.split()[0]}.csv", index=False)

print(f"\n{'Modelo':32s} {'Nota':>6s} {'Med.':>6s} {'Ganha':>6s} {'Secas':>6s} {'2005–23':>8s} {'Mín 2024':>9s}")
for k, v in res.items():
    print(f"{k:32s} {v['nota']:6.3f} {v['mediana']:6.3f} {v['ganha']:5.0f}% {v['nota_secas']:6.2f} {v['nota_2005_23']:8.3f} {v['min_2024']:7.2f} m")
print("\nMínimo previsto nas secas (real: 1997 14,34 · 2005 14,75 · 2010 13,63 · 2023 12,70):")
for k, v in res.items(): print(f"  {k:32s} {v['secas']}")
json.dump(res, open("resultados_montante.json", "w", encoding="utf-8"), indent=1, default=float)
pd.to_pickle(dict(todas=todas, t24=t24, base=base), "previsoes_montante.pkl")
