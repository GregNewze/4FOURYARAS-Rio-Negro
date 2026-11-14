#!/usr/bin/env python3
"""
Roda o projeto inteiro, em ordem, do zero.

    python rodar_tudo.py                  # usa os dados que já estão na pasta dados_reais/
    python rodar_tudo.py --baixar-ana     # antes, baixa de novo as estações da ANA (precisa de internet)
    python rodar_tudo.py --sem-relatorio  # só os modelos e a submissão

Saídas principais:
    entregas/submission_M20_conjunto.csv   previsão diária jul–dez (cota provável + faixa calibrada)
    relatorio_revisao.html                 relatório interativo (abre no navegador)
"""
import argparse, shutil, subprocess, sys, time
from pathlib import Path

ETAPAS = [
    ("dados_reais.py",        "Dados oficiais de clima (El Niño, Atlântico)"),
    ("modelo_clima.py",       "Modelos M5–M10 e teste de 34 anos"),
    ("dados_graficos.py",     "Dados dos gráficos (série, decomposição, a cola)"),
    ("modelo_montante.py",    "Modelos M11–M13 (Rio Negro a montante e chuva)"),
    ("modelo_m15.py",         "Modelo M15 (treino com 1979+)"),
    ("modelo_solimoes.py",    "Modelos M16–M19 (Solimões, represamento, Rio Branco)"),
    ("modelo_conjunto.py",    "Modelo M20 (média de 5 modelos) + faixa calibrada"),
    ("dados_graficos_m20.py", "Dados dos gráficos do M20"),
    ("montar_relatorio.py",   "Relatório interativo"),
]


def rodar(script, titulo):
    print(f"\n{'=' * 70}\n▶ {titulo}  ({script})\n{'=' * 70}", flush=True)
    t = time.time()
    r = subprocess.run([sys.executable, script])
    if r.returncode != 0:
        sys.exit(f"\n✗ Falhou em {script}. Corrija o erro acima e rode de novo.")
    print(f"✓ {script} em {time.time() - t:.0f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baixar-ana", action="store_true", help="baixa de novo as estações da ANA antes de rodar")
    ap.add_argument("--sem-relatorio", action="store_true", help="não gera os gráficos nem o relatório")
    a = ap.parse_args()
    inicio = time.time()
    if a.baixar_ana:
        rodar("baixar_hidroweb.py", "Baixando estações da ANA (HidroWeb)")
    etapas = ETAPAS[:-2] if a.sem_relatorio else ETAPAS
    if a.sem_relatorio:
        etapas = [e for e in etapas if e[0] != "dados_graficos.py"]
    for script, titulo in etapas:
        rodar(script, titulo)
    Path("entregas").mkdir(exist_ok=True)
    shutil.copy("submission_M20_conjunto.csv", "entregas/submission_M20_conjunto.csv")
    print(f"\n✓ Tudo pronto em {(time.time() - inicio) / 60:.1f} min.")
    print("  → entregas/submission_M20_conjunto.csv")
    if not a.sem_relatorio:
        print("  → relatorio_revisao.html (abra no navegador)")


if __name__ == "__main__":
    main()
