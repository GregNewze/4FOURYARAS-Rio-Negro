<div align="center">

# 4(FOUR)YARAS · Previsão da seca do Rio Negro

**Hackathon Samsung Ocean · trilha IA · Manaus, 14/11/2026**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![LightGBM](https://img.shields.io/badge/modelo-LightGBM-2E7D32)
![Dados](https://img.shields.io/badge/dados-ANA%20%2B%20NOAA-1E4D7B)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-C8A46E)

</div>

![Capa do relatório: o modelo para em 14,5 m](docs/img/capa.png)

O desafio: prever a cota diária do Rio Negro no Porto de Manaus de **1º de julho a 31 de dezembro de 2024**, usando só informação disponível até **30/06/2024**.

> **Resultado (modelo M20):** fundo do rio previsto em **14,51 m** no fim de outubro de 2024, com cenário pessimista até 11,9 m. No teste com 34 anos passados (1990–2023), o M20 erra em média **1,58 m em outubro–novembro** e tem nota média **1,52**, contra 1,75 de usar só a média histórica.

## Equipe 4(FOUR)YARAS

Érico · Henrique · Ian · Gabi

## Resultados

### A previsão para 2024

Em azul, o rio observado até o corte de 30/06. Em verde, a previsão do M20 com a faixa pessimista–otimista. A linha pontilhada é a média histórica: em junho, ela dizia que o rio pararia perto de 18 m.

![Previsão do M20 para julho a dezembro de 2024](docs/img/previsao_2024.png)

### Testado em 34 anos sem ver a resposta

Para cada ano de 1990 a 2023, o modelo foi treinado só com os anos anteriores e comparado com o que o rio fez. Barras menores são melhores; os triângulos marcam as grandes secas (1997, 2005, 2010, 2023).

![Nota por ano: média histórica, M9 e M20](docs/img/teste_34_anos.png)

### O que avisava a seca em junho

Em 30/06/2024 a chuva e o Rio Negro lá em cima estavam normais. Só o **Solimões**, já 1,5–2,6 m abaixo do normal, e o **Atlântico quente** avisavam a seca. A faixa cinza é o intervalo histórico e a linha tracejada, a média.

![Rios a montante até 30/06/2024 comparados com o histórico](docs/img/pistas_junho_2024.png)

### O erro que encontramos: a "cola"

A primeira versão tinha nota 0,57, boa demais. Ela usava a cota real de julho a dezembro como entrada, sem querer. Em vermelho, a previsão "com cola", colada no real; em marrom, a mesma previsão feita dia a dia, sem ver o futuro. Corrigir isso foi o que levou ao M20.

![Comparação da previsão com e sem vazamento de dados em 2023](docs/img/erro_da_cola.png)

O relatório completo, interativo e com todos os gráficos, é gerado em `relatorio_revisao.html` ao rodar o projeto.

---

## Rodar em 3 comandos

Precisa de Python 3.10 ou mais novo.

```bash
git clone https://github.com/GregNewze/4FOURYARAS-Rio-Negro.git
cd 4FOURYARAS-Rio-Negro
pip install -r requirements.txt
python rodar_tudo.py
```

Leva uns 5 minutos. No final:

| Arquivo | O que é |
|---|---|
| `entregas/submission_M20_conjunto.csv` | Previsão de 184 dias: `cota` (provável), `cota_q10` (pessimista), `cota_q90` (otimista) |
| `relatorio_revisao.html` | Relatório interativo com todos os gráficos (abra no navegador) |
| `MODELOS.md` | Registro de todos os 20 modelos testados e por que ficaram ou saíram |

## Como o modelo funciona (sem jargão)

1. **O que é normal:** para cada dia do ano, a média do rio nos 40 anos anteriores.
2. **Prever o desvio do normal**, não a cota: "o rio vai ficar 3 m abaixo do normal em outubro".
3. **Pistas de 30 de junho**, todas conhecidas antes do corte:
   - o rio em Manaus (nível, ritmo de descida, tamanho da cheia);
   - o **Oceano Atlântico Norte** (a pista de clima mais forte);
   - o **El Niño** (Pacífico);
   - o **Rio Solimões** em Manacapuru e Tabatinga, e o **represamento** (Solimões − Negro);
   - o **Rio Branco** em Boa Vista.
4. **Cinco versões do modelo** (LightGBM), cada uma com um grupo de pistas, treinadas com os anos de 1979 em diante.
5. **A média das cinco** é a previsão final. A faixa pessimista–otimista vem do erro real que o modelo teve nos testes.

**O que descobrimos:** em junho de 2024 a chuva na bacia e o Rio Negro lá em cima estavam normais. Só o **Atlântico quente** e o **Solimões já 1,5–2,6 m abaixo do normal** avisavam a seca.

## Atualizar os dados

**Estações da ANA (nível dos rios e chuva):** baixa direto do HidroWeb e corta na data do `config.py`.

```bash
python baixar_hidroweb.py                          # baixa todas as estações usadas no projeto
python baixar_hidroweb.py --inventario "BARCELOS"  # lista as estações de um município
python baixar_hidroweb.py --estacao 14100000:cota  # baixa uma estação específica (cota ou chuva)
python rodar_tudo.py --baixar-ana                  # baixa e roda tudo em seguida
```

**Clima (NOAA):** `python atualizar_clima.py` baixa as versões atuais do El Niño e do Atlântico e diz o que trocar no `config.py`.

**Prever outro ano (ex.: 2027):**
1. Em `config.py`, troque `ANO = 2027`.
2. Atualize o `train.csv` com a cota de Manaus até 30/06/2027.
3. Rode `python atualizar_clima.py` e `python baixar_hidroweb.py`.
4. Rode `python rodar_tudo.py --sem-relatorio`. O relatório tem textos escritos para 2024.

## A regra do corte (30/06)

Nenhum dado posterior ao corte entra no treino, nas pistas ou na previsão:

- o `baixar_hidroweb.py` corta cada série na data do `config.py`;
- o El Niño e o Atlântico são **cópias dos arquivos oficiais como estavam publicados em junho de 2024** (`dados_reais/fontes/`);
- o "normal" de cada pista usa só anos anteriores ao ano previsto;
- o gabarito (`test.csv`) não faz parte do repositório.

## Estrutura

```
config.py               ano, data de corte, arquivos de clima  ← mude aqui
rodar_tudo.py           roda tudo em ordem
baixar_hidroweb.py      baixa estações da ANA
atualizar_clima.py      baixa índices da NOAA
dados_reais.py          lê El Niño, Niño 3.4 e Atlântico respeitando o corte
modelo_clima.py         M5–M10 e o teste de 34 anos
modelo_montante.py      M11–M13 (Rio Negro a montante e chuva)
modelo_m15.py           M15 (treino 1979+)
modelo_solimoes.py      M16–M19 (Solimões, represamento, Rio Branco)
modelo_conjunto.py      M20 = média de 5 modelos + faixa calibrada   ← modelo final
dados_graficos*.py      dados dos gráficos
montar_relatorio.py     relatório interativo (com estilo_relatorio.py)
train.csv               cota diária de Manaus 1902 → 30/06/2024
dados_reais/            dados oficiais (NOAA e ANA) já cortados em 30/06/2024
fontes/                 fontes tipográficas e Plotly embutidos no relatório
entregas/               submissão final
```

`hackathon_rio_negro.py`, `exogenas_delays.py` e `previsao_honesta.py` são da **primeira versão** e ficam só como histórico (usados para mostrar no relatório o erro de vazamento que corrigimos). Não use para previsão.

## Fontes dos dados

| Dado | Fonte |
|---|---|
| Cota de Manaus | ANA, estação 14990000 (`train.csv`, conferido com o HidroWeb) |
| Rio Negro a montante | ANA HidroWeb: São Gabriel 14320001, Serrinha 14420000, Barcelos 14480002 |
| Solimões e Rio Branco | ANA HidroWeb: Manacapuru 14100000, Tabatinga 10100000, Boa Vista 14620000 |
| Chuva na bacia | ANA HidroWeb: 00066000, 00065001, 00063000, 00162000, 00161002, 00260006 |
| El Niño (ONI) e Niño 3.4 | NOAA CPC, cópia de 14/06/2024 (github.com/ahuang11/oni) |
| Atlântico Norte (TNA) | NOAA PSL (`tna.data`), cortado em maio/2024 |

## Licença

Código sob licença MIT (ver `LICENSE`). Fontes tipográficas sob SIL Open Font License e Plotly sob MIT (ver `fontes/LICENCAS.md`). Os dados são públicos, da ANA e da NOAA.
