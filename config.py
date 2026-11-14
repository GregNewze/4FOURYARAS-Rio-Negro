"""
CONFIGURAÇÃO ÚNICA DO PROJETO — mude aqui, não nos scripts.

ANO   : ano cujo 2º semestre (jul–dez) será previsto.
CORTE : último dia de informação permitida (regra do hackathon: 30/06 do ANO).
        Nenhum dado posterior a essa data é usado em treino, pistas ou previsão.
"""
ANO = 2024
CORTE = f"{ANO}-06-30"

# Teste "como se fosse o passado": cada ano de TESTE_INICIO até ANO-1 é previsto sem ser visto.
TESTE_INICIO = 1990
# O M20 treina só com anos a partir daqui (secas recentes são mais fortes que as de 1950–70).
TREINO_INICIO_M20 = 1979

# Arquivos de clima (NOAA). Os padrões são as cópias publicadas antes de 30/06/2024.
# Para outro ANO, rode `python atualizar_clima.py` e aponte para os arquivos novos.
ARQ_ONI = "oni_cpc_snapshot_20240614.csv"
ARQ_NINO = "nino_mensal_cpc_snapshot_20240614.csv"
ARQ_TNA = "tna_psl_safra_set2024.data"
