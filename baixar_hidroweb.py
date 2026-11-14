#!/usr/bin/env python3
"""
Baixa séries diárias da ANA (HidroWeb) pelo serviço público HidroSerieHistorica
(o mesmo usado pelo pacote hydrobr). Rode no SEU computador — precisa de internet.

    pip install requests pandas
    python baixar_hidroweb.py                 # baixa as estações da lista padrão
    python baixar_hidroweb.py --inventario "SAO GABRIEL DA CACHOEIRA"   # lista estações de chuva do município

Saída: pasta dados_hidroweb/ com um CSV por estação (data, valor, consistencia),
SEMPRE cortado na data CORTE do config.py (regra do hackathon). Cotas em metros, chuva em mm.
"""
import argparse, calendar, os, sys, time
import xml.etree.ElementTree as ET
import pandas as pd
import requests
import config

URLS = ["http://telemetriaws1.ana.gov.br/ServiceANA.asmx", "https://telemetriaws1.ana.gov.br/ServiceANA.asmx"]
CORTE = pd.Timestamp(config.CORTE)
TIPO = {"cota": ("1", "Cota"), "chuva": ("2", "Chuva"), "vazao": ("3", "Vazao")}

# Estações do Rio Negro. Códigos de nível confirmados em material do SGB/ANA;
# códigos de chuva tirados do inventário da ANA (lista ANAF do pacote hydrobr).
ESTACOES = [
    # (código, tipo, nome)
    ("14990000", "cota",  "Manaus - Porto (para conferir com o train.csv)"),
    ("14320001", "cota",  "São Gabriel da Cachoeira - Rio Negro"),
    ("14480002", "cota",  "Barcelos - Rio Negro"),
    ("14420000", "cota",  "Serrinha - Rio Negro (Santa Isabel)"),
    ("00067000", "chuva", "São Gabriel da Cachoeira (INMET)"),
    ("00066000", "chuva", "Livramento (São Gabriel)"),
    ("00065001", "chuva", "Tapuruquara (Santa Isabel do Rio Negro)"),
    ("00063000", "chuva", "Cumaru (Barcelos)"),
    ("00062002", "chuva", "Barcelos"),
    ("00162000", "chuva", "Carvoeiro (Barcelos)"),
    ("00161002", "chuva", "Moura (Barcelos)"),
    ("00260006", "chuva", "Novo Airão"),
    ("14100000", "cota",  "Manacapuru - Rio Solimões"),
    ("10100000", "cota",  "Tabatinga - Rio Solimões"),
    ("14620000", "cota",  "Boa Vista - Rio Branco"),
]


def chamar(metodo, params):
    erro = None
    for base in URLS:
        for tentativa in range(3):
            try:
                r = requests.get(f"{base}/{metodo}", params=params, timeout=180)
                r.raise_for_status()
                return ET.fromstring(r.content)
            except Exception as e:
                erro = e
                time.sleep(3 * (tentativa + 1))
    raise RuntimeError(f"Falha ao acessar a ANA ({metodo}): {erro}")


def serie(codigo, tipo):
    cod_tipo, prefixo = TIPO[tipo]
    raiz = chamar("HidroSerieHistorica", {"codEstacao": codigo.lstrip("0") or "0", "dataInicio": "",
                                          "dataFim": "", "tipoDados": cod_tipo, "nivelConsistencia": ""})
    linhas = []
    for mes in raiz.iter("SerieHistorica"):
        cons = int(mes.findtext("NivelConsistencia") or 1)           # 1 = bruto, 2 = consistido
        txt_data = (mes.findtext("DataHora") or "").strip()
        # A ANA pode devolver "2024-06-01 00:00:00" (ISO) ou "01/06/2024 00:00:00"
        d0 = pd.to_datetime(txt_data[:10], format="%Y-%m-%d") if txt_data[4:5] == "-" else pd.to_datetime(txt_data[:10], dayfirst=True)
        for dia in range(1, calendar.monthrange(d0.year, d0.month)[1] + 1):
            txt = mes.findtext(f"{prefixo}{dia:02d}")
            if txt not in (None, ""):
                linhas.append((pd.Timestamp(d0.year, d0.month, dia), float(txt), cons))
    if not linhas:
        return pd.DataFrame(columns=["data", "valor", "consistencia"])
    df = pd.DataFrame(linhas, columns=["data", "valor", "consistencia"])
    # Quando há dado bruto e consistido no mesmo dia, fica o consistido.
    df = df.sort_values(["data", "consistencia"]).drop_duplicates("data", keep="last")
    if tipo == "cota":
        df["valor"] = df["valor"] / 100.0                            # cm → m
    return df[df["data"] <= CORTE].reset_index(drop=True)            # regra do corte


def inventario(municipio):
    for tp, nome in (("2", "CHUVA"), ("1", "NÍVEL/VAZÃO")):
        raiz = chamar("HidroInventario", {"codEstDE": "", "codEstATE": "", "tpEst": tp, "nmEst": "", "nmRio": "",
                                          "codSubBacia": "", "codBacia": "", "nmMunicipio": municipio, "nmEstado": "",
                                          "sgResp": "", "sgOper": "", "telemetrica": ""})
        print(f"\n== Estações de {nome} em {municipio}")
        for t in raiz.iter("Table"):
            print(f"  {int(t.findtext('Codigo')):08d}  {t.findtext('Nome')}  ({t.findtext('ResponsavelSigla')})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pasta", default="dados_reais/hidroweb")
    ap.add_argument("--inventario", help="lista as estações de um município, ex.: 'BARCELOS'")
    ap.add_argument("--estacao", action="append", default=[], help="código:tipo, ex.: 14320001:cota")
    a = ap.parse_args()
    if a.inventario:
        return inventario(a.inventario.upper())
    lista = [(c.split(":")[0], c.split(":")[1], c) for c in a.estacao] or ESTACOES
    os.makedirs(a.pasta, exist_ok=True)
    resumo = []
    for codigo, tipo, nome in lista:
        print(f"Baixando {codigo} ({tipo}) — {nome} ...", end=" ", flush=True)
        try:
            df = serie(codigo, tipo)
        except Exception as e:
            print(f"ERRO: {e}"); resumo.append((codigo, tipo, nome, "erro", "", "", 0)); continue
        arq = os.path.join(a.pasta, f"{tipo}_{codigo}.csv")
        df.to_csv(arq, index=False)
        if len(df):
            pct_cons = (df["consistencia"] == 2).mean() * 100
            print(f"{len(df)} dias, {df.data.min():%d/%m/%Y} → {df.data.max():%d/%m/%Y}, {pct_cons:.0f}% consistido")
            resumo.append((codigo, tipo, nome, "ok", df.data.min().date(), df.data.max().date(), len(df)))
        else:
            print("sem dados"); resumo.append((codigo, tipo, nome, "vazio", "", "", 0))
    pd.DataFrame(resumo, columns=["codigo", "tipo", "nome", "status", "inicio", "fim", "dias"]).to_csv(
        os.path.join(a.pasta, "_resumo.csv"), index=False)
    print(f"\nPronto. Arquivos em {a.pasta}/ (todos cortados em 30/06/2024). Veja _resumo.csv.")


if __name__ == "__main__":
    sys.exit(main())
