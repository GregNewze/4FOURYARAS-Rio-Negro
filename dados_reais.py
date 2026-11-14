"""
DADOS REAIS (oficiais) — tudo como estava disponível até 30/06/2024.
Substitui os valores digitados de memória de exogenas_delays.py.

Fontes (arquivos originais em dados_reais/fontes/):
  1. ONI sazonal — NOAA CPC (oni.ascii.txt, ERSSTv5), cópia de 14/06/2024
     do espelho github.com/ahuang11/oni (commit 357f1be). Último valor: MAM/2024.
  2. Niño 3.4 mensal — NOAA CPC (sstoi.indices), mesma cópia. Último valor: mai/2024.
  3. TNA (Atlântico Norte tropical) — NOAA PSL (psl.noaa.gov/data/correlation/tna.data),
     cópia com dados até ago/2024 (github.com/heraclixus/Climate_GraphODE).
     Cortado em mai/2024 (último mês publicado antes de 30/06/2024).
     Obs.: a safra de 2026 do PSL usa outra referência (~0,25 °C mais baixa) — não usar.
  4. Previsão oficial CPC de 13/06/2024 (Forma Legítima 2): probabilidades de La Niña,
     transcritas do ENSO Diagnostic Discussion de 13/06/2024 (via IRI June 2024 Quick Look).

NÃO disponível neste ambiente: cota diária de São Gabriel da Cachoeira (ANA 14320001)
e Barcelos (ANA 14480002) — baixar no HidroWeb (ver MODELOS.md).
"""
import pathlib
import numpy as np
import pandas as pd
import config

F = pathlib.Path(__file__).parent / "dados_reais" / "fontes"
CORTE = pd.Timestamp(config.CORTE)
ANO = config.ANO

# Mês central de cada estação de 3 meses do ONI
_CENTRO = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6,
           "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12}


def oni_mensal() -> pd.DataFrame:
    """ONI oficial: data (mês central da estação), oni."""
    d = pd.read_csv(F / config.ARQ_ONI)
    d["data"] = pd.to_datetime(dict(year=d["year"], month=d["season"].map(_CENTRO), day=1))
    d = d[d["data"] <= pd.Timestamp(ANO, 4, 1)]          # em 30/06 o último ONI publicado é o de mar–mai
    return d[["data", "anom_c"]].rename(columns={"anom_c": "oni"}).sort_values("data").reset_index(drop=True)


def nino34_mensal() -> pd.DataFrame:
    """Anomalia mensal do Niño 3.4 (CPC): data, nino34."""
    d = pd.read_csv(F / config.ARQ_NINO, index_col=0, parse_dates=True)
    d = d[["nino3.4_anom"]].dropna().rename(columns={"nino3.4_anom": "nino34"})
    d = d[d.index <= pd.Timestamp(ANO, 5, 1)]          # último mês publicado antes do corte
    return d.rename_axis("data").reset_index()


def tna_mensal() -> pd.DataFrame:
    """TNA oficial (PSL), cortado em mai/2024: data, tna."""
    linhas = (F / config.ARQ_TNA).read_text(encoding="utf-8").splitlines()
    reg = []
    for ln in linhas[1:]:
        p = ln.split()
        if len(p) == 13 and p[0].isdigit():
            for m, v in enumerate(p[1:], 1):
                v = float(v)
                if v > -99:
                    reg.append((pd.Timestamp(int(p[0]), m, 1), v))
    d = pd.DataFrame(reg, columns=["data", "tna"])
    return d[d["data"] <= pd.Timestamp(ANO, 5, 1)].reset_index(drop=True)


# Previsão oficial CPC de 13/06/2024 — probabilidades (%) por estação de 3 meses
CPC_PREVISAO_20240613 = pd.DataFrame({
    "estacao": ["MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ", "DJF", "JFM"],
    "la_nina": [2, 39, 65, 75, 81, 84, 85, 81, 73],
    "neutro":  [97, 60, 34, 24, 18, 15, 14, 18, 26],
    "el_nino": [1, 1, 1, 1, 1, 1, 1, 1, 1],
})


def features_clima(ano: int) -> dict:
    """Pistas de clima conhecidas em 30/06 do ano (respeitando o atraso de publicação:
    em 30/06 o último ONI publicado é MAM e o último mês de Niño3.4/TNA é maio)."""
    oni = oni_mensal().set_index("data")["oni"]
    tna = tna_mensal().set_index("data")["tna"]
    n34 = nino34_mensal().set_index("data")["nino34"]
    g = lambda s, a, m: s.get(pd.Timestamp(a, m, 1), np.nan)
    return dict(
        oni_mam=g(oni, ano, 4),                         # ONI de mar–mai do ano
        oni_djf=g(oni, ano, 1),                         # pico do inverno anterior
        oni_tend=g(oni, ano, 4) - g(oni, ano, 1),       # está esfriando ou esquentando?
        oni_ond_ant=g(oni, ano - 1, 11),                # out–dez do ano anterior
        nino34_mai=g(n34, ano, 5),
        tna_mam=np.nanmean([g(tna, ano, m) for m in (3, 4, 5)]),
        tna_mai=g(tna, ano, 5),
    )


if __name__ == "__main__":
    o, n, t = oni_mensal(), nino34_mensal(), tna_mensal()
    print(f"ONI    : {o.data.min():%Y-%m} → {o.data.max():%Y-%m}  ({len(o)} meses)")
    print(f"Niño3.4: {n.data.min():%Y-%m} → {n.data.max():%Y-%m}  ({len(n)} meses)")
    print(f"TNA    : {t.data.min():%Y-%m} → {t.data.max():%Y-%m}  ({len(t)} meses)")
    for a in (2010, 2015, 2023, ANO):
        print(a, {k: round(v, 2) for k, v in features_clima(a).items()})
    out = pathlib.Path("dados_reais")
    o.to_csv(out / "oni_oficial.csv", index=False)
    n.to_csv(out / "nino34_oficial.csv", index=False)
    t.to_csv(out / "tna_oficial.csv", index=False)
    CPC_PREVISAO_20240613.to_csv(out / "cpc_previsao_20240613.csv", index=False)
