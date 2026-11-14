# Registro de modelos — Seca do Rio Negro (Hackathon Samsung Ocean)

Regra do time: **todo modelo novo ganha um ID (M + número), uma linha nesta tabela e um commit.**
A escolha do modelo é feita pelo **backtest** (validação ano a ano, 1990–2023), nunca pela nota contra o gabarito.

| ID | Nome | Arquivo | Status | Validação honesta | Observação |
|----|------|---------|--------|-------------------|------------|
| B1 | Persistência | `hackathon_rio_negro.py` | ❌ vazamento | — | Usava a cota real do dia anterior |
| B2 | Naive sazonal (média dos 5 anos) | `hackathon_rio_negro.py` | ✅ honesto | — | Só histórico |
| B3 | AR linear | `hackathon_rio_negro.py` | ❌ vazamento | — | Lags vindos do test.csv |
| M0 | LightGBM univariável ("v0") | `hackathon_rio_negro.py` | ❌ vazamento | nota 0.63 (inválida) | Pedido do facilitador |
| M1 | LightGBM + exógenas ONI/SGC | `hackathon_rio_negro.py` | ❌ vazamento | nota 0.57 (inválida) | Era o `submission.csv` — **não enviar** |
| M2 | LightGBM recursivo univariável | `previsao_honesta.py` | ✅ honesto | 2023: 3.47 | Trava em linha reta após ~3 meses |
| M3 | LightGBM recursivo + exógenas | `previsao_honesta.py` | ✅ honesto | 2023: 4.45 | Instável; ONI só desde 2010 |
| M4 | Climatologia + anomalia de junho | `previsao_honesta.py` | ✅ honesto | 2023: 4.84 | Baseline simples |
| M5 | Modelo direto, só rio | `modelo_clima.py` | ✅ anterior | média 1.64 (1.68 na base 1951+) | Ganha da climatologia em 59% dos anos |
| M6 | Modelo direto (Ridge) | (só no histórico) | ✅ honesto | média 1.68 | Comparativo linear |
| M7 | M5 + memória do ano anterior | (só no histórico) | ✅ honesto | média 1.68 | Não melhorou |
| M8 | Rio + El Niño (ONI oficial) | `modelo_clima.py` | ✅ honesto | média 1.74 | Piorou: El Niño sozinho confunde |
| M9 | Rio + El Niño + Atlântico (dados oficiais) | `modelo_clima.py` | ✅ anterior | média 1.59 · secas 3.24 | Ganha da média histórica em 68% dos anos |
| M10 | Rio + Atlântico | `modelo_clima.py` | ✅ honesto | média 1.61 | Reserva |
| M11 | M9 + rio a montante (São Gabriel, Serrinha, Barcelos) | `modelo_montante.py` | ✅ honesto | média 1.75 | Piorou: em jun/2024 o rio a montante ainda subia |
| M12 | M9 + montante + chuva na bacia (6 estações ANA) | `modelo_montante.py` | ✅ honesto | média 1.71 | Piorou |
| M13 | Rio + montante + chuva (sem oceano) | `modelo_montante.py` | ✅ honesto | média 1.66 | Mínimo 2024 em 17,7 m |
| M15 | M9 treinado só com 1979+ + faixa calibrada | `modelo_m15.py` | ✅ anterior | média 1.55 · secas 2.26 | Bem melhor nas secas que o M9 |
| M16 | M15 + Solimões (Manacapuru 14100000, Tabatinga 10100000) | `modelo_solimoes.py` | ✅ honesto | média 1.58 · secas 2.45 | Em 30/06/2024 o Solimões já estava 1,5–2,6 m abaixo do normal |
| M17 | M15 + represamento (Manacapuru − Manaus) | `modelo_solimoes.py` | ✅ honesto | média 1.51 · secas 2.36 | |
| M18 | M15 + Solimões + represamento | `modelo_solimoes.py` | ✅ honesto | média 1.54 · secas 2.42 | |
| M19 | M15 + Rio Branco (Boa Vista 14620000) | `modelo_solimoes.py` | ✅ honesto | média 1.53 · secas 2.16 | Em jun/2024 o Branco estava cheio |
| **M20** | **Média de M15–M19, mesmo peso** + faixa calibrada | `modelo_conjunto.py` | ✅ **base atual** | **média 1.52 · 2005–23: 1.45** | Nenhum modelo escolhido pelo teste. Enviar `submission_M20_conjunto.csv` |
| C0 | Climatologia pura | `modelo_direto.py` | ✅ régua | média 1.75 | O "chute de vovó" |

## Métricas detalhadas do M5 (`resultados_backtest.json`, gerado por `avaliar.py`)

- Nota média 1.644 = 0.60 × 1.706 (RMSE out–nov) + 0.25 × 1.380 (RMSE jul–dez) + 0.15 × 1.832 (erro do mínimo)
- Faixa q10–q90 contém o real em **55%** dos dias (deveria ser 80%), então ela é estreita demais
- Real abaixo do q10 em 29% dos dias (deveria ser 10%); nos anos de seca, 67%
- Bônus (q10 < 14 m em ≥10% de outubro) obtido em 1 de 34 anos

## Dados oficiais (`dados_reais.py`, arquivos em `dados_reais/fontes/`)

- ONI e Niño 3.4: NOAA CPC, cópia de **14/06/2024** (github.com/ahuang11/oni, commit 357f1be)
- TNA: NOAA PSL, safra até ago/2024 (github.com/heraclixus/Climate_GraphODE), cortado em mai/2024
- Previsão CPC de 13/06/2024: 65% La Niña em JAS, 85% em NDJ
- HidroWeb (ANA), baixado em 14/11/2026 com `baixar_hidroweb.py`, cortado em 30/06/2024 (`dados_reais/hidroweb/`): cotas de São Gabriel 14320001, Serrinha 14420000, Barcelos 14480002, Manaus 14990000 (confere com o train.csv); chuva em 00066000, 00065001, 00063000, 00162000, 00161002, 00260006; Solimões em Manacapuru 14100000 e Tabatinga 10100000; Rio Branco em Boa Vista 14620000
- Os valores antigos de `exogenas_delays.py` (digitados de memória) **não devem ser usados**

## Arquivos

- `train.csv`: cota de 1902 a 30/06/2024 (versionado)
- `test.csv`: gabarito confidencial do hackathon, **não faz parte do repositório**
- `submission_M20_conjunto.csv`: **previsão atual** (média de M15–M19 + faixa calibrada pelo erro do teste)

## Como registrar um modelo novo

1. Criar o script e rodar o teste dos 34 anos (veja `modelo_solimoes.py` como exemplo)
2. Adicionar a linha na tabela com a nota média do backtest
3. `git add <arquivos> && git commit -m "M8: <o que mudou>" && git tag M8`

## Atenção sobre a escolha do M15
Foi escolhido depois de testar 5 variações nos mesmos 34 anos, então a nota 1,55 pode estar um pouco otimista.
A melhora nas secas (nota 2,26 contra 3,24 do M9) é grande demais para ser só sorte da escolha, mas a diferença na média geral (0,05 m) não é.

## Por que o M20 é uma média
M15–M19 ficaram com notas muito próximas (1,51 a 1,58) no teste de 34 anos. Escolher o "melhor" entre eles seria escolher pelo acaso.
A média dos cinco, com o mesmo peso, não depende de escolha e ficou entre os melhores (1,52; 1,45 em 2005–2023).
