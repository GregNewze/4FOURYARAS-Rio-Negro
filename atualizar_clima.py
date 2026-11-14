#!/usr/bin/env python3
"""
Baixa as versões ATUAIS dos índices de clima da NOAA (precisa de internet):

  - ONI e Niño 3.4 mensal (NOAA CPC, via espelho github.com/ahuang11/oni, atualizado todo mês)
  - TNA, Atlântico Norte tropical (NOAA PSL)

Salva em dados_reais/fontes/ com a data de hoje no nome e mostra o que mudar no config.py.

ATENÇÃO À REGRA DO CORTE: para reproduzir a previsão de 2024 do hackathon, use os arquivos
que já vêm no repositório (cópias de 14/06/2024). Os arquivos de hoje podem ter valores
revisados depois de 30/06/2024 e, no caso do TNA, outra referência de temperatura.
Use os arquivos novos para prever um ANO novo (ex.: 2027), sempre com o mesmo arquivo
para todos os anos do treino.
"""
from datetime import date
from pathlib import Path
import requests

F = Path("dados_reais/fontes")
HOJE = date.today().strftime("%Y%m%d")
FONTES = {
    "ARQ_ONI":  ("https://raw.githubusercontent.com/ahuang11/oni/master/oni.csv", f"oni_cpc_{HOJE}.csv"),
    "ARQ_NINO": ("https://raw.githubusercontent.com/ahuang11/oni/master/nino_ml.csv", f"nino_mensal_cpc_{HOJE}.csv"),
    "ARQ_TNA":  ("https://psl.noaa.gov/data/correlation/tna.data", f"tna_psl_{HOJE}.data"),
}


def main():
    F.mkdir(parents=True, exist_ok=True)
    novos = {}
    for chave, (url, nome) in FONTES.items():
        print(f"Baixando {url} ...", end=" ", flush=True)
        try:
            r = requests.get(url, timeout=120)
            r.raise_for_status()
            (F / nome).write_bytes(r.content)
            novos[chave] = nome
            print(f"ok → {F / nome}")
        except Exception as e:
            print(f"ERRO: {e}")
    if novos:
        print("\nPara usar os arquivos novos, troque no config.py:")
        for k, v in novos.items():
            print(f'    {k} = "{v}"')


if __name__ == "__main__":
    main()
