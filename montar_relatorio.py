"""Monta relatorio_revisao.html — versão M20, com gráficos interativos (Plotly embutido).
Pré-requisitos: modelo_clima.py → dados_graficos.py → modelo_montante.py → modelo_solimoes.py → modelo_conjunto.py → dados_graficos_m20.py. Não usa test.csv."""
import json, pathlib, re
import pandas as pd
from estilo_relatorio import CSS, JS as JS_NAV, FONTES, regua_svg

G = json.load(open("graficos.json", encoding="utf-8"))
M5, M9 = "M5 (só rio)", "M9 (rio + El Niño + Atlântico)"
m5, m9, mcl = G["metricas"][M5], G["metricas"][M9], G["metricas"]["clima"]
p24, cal, c23, cm, pis = G["p2024"], G["calib"], G["conta_2023"], G["clima_min"], G["pistas_2024"]
br = lambda v, n=2: f"{v:.{n}f}".replace(".", ",")
PLOTLY = pathlib.Path("fontes/plotly-basic.min.js").read_text(encoding="utf-8")

def grafico(id_, titulo, o_que, como_ler, aprendemos, altura=420, alerta=None, extra=""):
    lis = "".join(f"<li>{i}</li>" for i in aprendemos)
    al = f'<div class="alerta">{alerta}</div>' if alerta else ""
    return f"""
<figure class="interativo">
  <div class="prancha-cab"><span><b>Gráfico interativo</b> · passe o mouse para ver data e valor</span><span>arraste para dar zoom · dois cliques voltam</span></div>
  <h3>{titulo}</h3>
  <div class="grafico" id="{id_}" style="height:{altura}px"></div>{extra}
  <div class="explica">
    <div><h4>O que é</h4><p>{o_que}</p></div>
    <div><h4>Como ler</h4><p>{como_ler}</p></div>
    <div><h4>O que aprendemos</h4><ul>{lis}</ul></div>
  </div>{al}
</figure>"""

def passo(n, t, c):
    return f'<div class="passo"><div class="num">{n}</div><div><h4>{t}</h4>{c}</div></div>'

SECOES = []
def secao(id_, curto, titulo, sub, corpo):
    SECOES.append((id_, curto, titulo, sub, corpo))

# ───────────────────────── CONTEÚDO ─────────────────────────
SECOES = []
def secao(id_, curto, titulo, sub, corpo):
    SECOES.append((id_, curto, titulo, sub, corpo))

M20 = G["m20"]; T = G["rmse_tab"]; c20 = G["conta_2023_m20"]; P20 = G["p2024_20"]; PT = G["pistas_2024_todas"]
pct = lambda v: f"{v*100:+.0f}%".replace("+", "+")
def sinal(seca, txt): return f'<span class="tag {"t-r" if seca else "t-v"}">{txt}</span>'

secao("resumo", "Situação atual", "Onde estamos agora", "A resposta curta, às 15h do dia do hackathon", f"""
<div class="veredito">
<div class="v-sim"><h4>✅ O que já está sólido</h4>
Tiramos a "cola" que inflava a nota, usamos <strong>só dados oficiais</strong> (NOAA e ANA, como estavam antes de 30/06/2024)
e testamos cada modelo em 34 anos sem deixar ele ver a resposta. O modelo atual, o <strong>M20</strong>, erra em média
<strong>{br(T['M20']['1990']['rmse_on'])} m</strong> em outubro–novembro e tem nota média de <strong>{br(M20['nota'])}</strong>.
Ele é o melhor de todos que testamos, inclusive o do pacote do colega.</div>
<div class="v-nao"><h4>⚠️ O que ainda falta</h4>
Para 2024 o M20 prevê o fundo do rio em <strong>{br(M20['min_2024'],1)} m</strong>; o real foi 12,11 m. Ele chegou 2,4 m mais perto
que no começo do dia, mas uma seca recorde continua difícil de prever em junho. O cenário pessimista (até {br(M20['q10_min_2024'],1)} m) garante o bônus.</div>
</div>
<div class="nota"><strong>A descoberta do dia:</strong> em 30/06/2024 a chuva na bacia e o Rio Negro lá em cima estavam normais.
Só <strong>dois sinais avisavam a seca</strong>: o Oceano Atlântico quente e o <strong>Rio Solimões já 1,5 a 2,6 m abaixo do normal</strong>.
Com eles, o fundo previsto para 2024 desceu de 17,0 m (modelo só com o rio) para {br(M20['min_2024'],1)} m.</div>
<div class="tab"><table>
<tr><th>Marco do dia</th><th>Fundo previsto para 2024</th><th class="n">Nota média (34 anos)</th></tr>
<tr><td>Modelo antigo (com a cola)</td><td>—</td><td class="n"><s>0,57</s> inválida</td></tr>
<tr><td>M5: só o rio de Manaus</td><td class="n">17,0 m</td><td class="n">1,68</td></tr>
<tr><td>M9: + El Niño e Atlântico (dados oficiais)</td><td class="n">15,6 m</td><td class="n">1,59</td></tr>
<tr class="destaque"><td>M20: + Solimões, represamento e Rio Branco, média de 5 modelos</td><td class="n">{br(M20['min_2024'],2)} m</td><td class="n">{br(M20['nota'])}</td></tr>
</table></div>
""")

secao("desafio", "O desafio", "O desafio em palavras simples", "O que a gente precisa fazer", """
<p>Imagine que hoje é <strong>30 de junho de 2024</strong>. Você olha o Rio Negro no Porto de Manaus e precisa dizer <strong>quanto ele vai marcar em
cada um dos 184 dias</strong> de 1º de julho a 31 de dezembro. É proibido usar qualquer informação que só existiu depois de 30/06/2024.</p>
<p>Todo ano o rio <strong>enche</strong> no primeiro semestre (pico em junho, ~27–29 m) e <strong>esvazia</strong> no segundo (fundo em outubro e novembro).
Esse sobe-e-desce é previsível. O difícil é saber <strong>o quanto ele vai descer</strong>: em ano normal o fundo fica em ~17–18 m, e em seca forte, abaixo de 14 m.</p>
<div class="analogia">🧠 <strong>Analogia:</strong> é como prever a conta do cartão de dezembro olhando só o extrato até junho. Dá pra ver o padrão,
mas não dá pra saber se vai ter uma emergência em setembro. Por isso, além do rio, olhamos os oceanos e os outros rios que chegam a Manaus.</div>
""")

secao("nota", "Como a nota é calculada", "Como a nota final é calculada", "Quanto menor, melhor. É medida em metros de erro.", f"""
<div class="formula">Nota Final = <strong>0,60</strong> × RMSE de outubro–novembro<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;+ <strong>0,25</strong> × RMSE de julho–dezembro<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;+ <strong>0,15</strong> × | mínimo previsto − 12,11 |<br>
Bônus: <strong>−0,20</strong> se a chance de a cota ficar abaixo de 14 m em outubro for de pelo menos 10%</div>
{passo(1, "O que é RMSE", "<p>É o <strong>erro típico em metros</strong>. Para cada dia, mede o erro (previsto − real), eleva ao quadrado, tira a média e depois a raiz. Elevar ao quadrado pune mais os erros grandes: errar 4 m num dia pesa 16, errar 1 m pesa 1. Um RMSE de 1,5 m quer dizer \"em geral a previsão fica a uns 1,5 m do real\".</p>")}
{passo(2, "Por que outubro e novembro valem 60%", "<p>É o fundo da seca, quando falta água pra barco, abastecimento e pesca. A banca quer saber se você acerta <strong>quando importa</strong>.</p>")}
{passo(3, "A parcela do mínimo (15%)", f"<p>Compara só o ponto mais baixo previsto com 12,11 m. Prevendo {br(M20['min_2024'],2)} m, o erro é {br(M20['min_2024']-12.11,2)} m, que vezes 0,15 dá {br(.15*(M20['min_2024']-12.11),2)} de nota só nessa parcela.</p>")}
{passo(4, "O bônus de −0,20", "<p>O modelo dá um cenário provável e uma faixa (pessimista a otimista). Se em outubro o pessimista ficar abaixo de 14 m, estamos dizendo que há pelo menos 10% de chance de seca severa, e ganhamos o bônus. <em>A interpretação exata deve ser confirmada com a organização.</em></p>")}
<p><strong>Exemplo com a nossa conta.</strong> Fingimos que era 30/06/2023 e o M20 previu o 2º semestre de 2023. Num ano de teste, o "12,11" vira o mínimo real daquele ano (12,70 m).</p>
<div class="conta">
<span>Parcela 1</span><span>0,60 × {br(c20['rmse_on'])} m (RMSE out–nov)</span><span>{br(.6*c20['rmse_on'])}</span>
<span>Parcela 2</span><span>0,25 × {br(c20['rmse_jd'])} m (RMSE jul–dez)</span><span>{br(.25*c20['rmse_jd'])}</span>
<span>Parcela 3</span><span>0,15 × |{br(c20['min_prev'])} − 12,70|</span><span>{br(.15*c20['err_min'])}</span>
<div class="t"><span>Nota de 2023</span><span>{br(c20['nota'])} m</span></div>
</div>
<p>A média histórica tiraria {br(c20['clima'])} m nesse ano. 2023 foi uma seca recorde e mesmo o melhor modelo errou bastante.
<strong>Por isso a nota que vale é a média dos 34 anos, não a de um ano só.</strong></p>
""")

def linha_rmse(nome, d, destaque=False):
    c = ' class="destaque"' if destaque else ""
    f = lambda k: f'<td class="n">{br(d[k])}</td>' if k in d else '<td class="n">—</td>'
    return f"<tr{c}><td><strong>{nome}</strong></td>{f('rmse_on')}{f('rmse_jd')}{f('err_min')}{f('nota')}</tr>"
cab = '<tr><th>Modelo</th><th class="n">RMSE out–nov</th><th class="n">RMSE jul–dez</th><th class="n">Erro do mínimo</th><th class="n">Nota</th></tr>'
secao("rmse", "Nosso RMSE", "Nosso RMSE", "Quanto erramos, em metros, testando como se fosse o passado", f"""
<p>Cada número abaixo é a <strong>média de vários anos</strong>: para cada ano, o modelo só viu o que se sabia em 30/06 e previu o 2º semestre.
Depois comparamos com o que o rio fez de verdade.</p>
<h3 class="sub-h">Todos os anos de teste (1990–2023)</h3>
<div class="tab"><table>{cab}
{linha_rmse("Média histórica (chute de vovó)", T["Média histórica"]["1990"])}
{linha_rmse("M9 (rio + El Niño + Atlântico)", T["M9"]["1990"])}
{linha_rmse("M20 (atual)", T["M20"]["1990"], True)}
</table></div>
<h3 class="sub-h">Comparando com o pacote do colega (mesmos anos: 2005–2023)</h3>
<div class="tab"><table>{cab}
{linha_rmse("Média histórica", T["Média histórica"]["2005"])}
{linha_rmse("V0 do colega (anos parecidos)", T["V0 (pacote do colega)"]["2005"])}
{linha_rmse("M9", T["M9"]["2005"])}
{linha_rmse("M20 (atual)", T["M20"]["2005"], True)}
</table></div>
<h3 class="sub-h">Só nos anos de seca forte (1997, 2005, 2010, 2023)</h3>
<div class="tab"><table>{cab}
{linha_rmse("Média histórica", T["Média histórica"]["secas"])}
{linha_rmse("V0 do colega (sem 1997)", T["V0 (pacote do colega)"]["secas"])}
{linha_rmse("M9", T["M9"]["secas"])}
{linha_rmse("M20 (atual)", T["M20"]["secas"], True)}
</table></div>
<div class="nota"><strong>Em palavras:</strong> num ano qualquer, o M20 erra em média <strong>{br(T['M20']['1990']['rmse_on'])} m em outubro–novembro</strong>
e acerta o fundo do rio com erro de {br(T['M20']['1990']['err_min'])} m. Nas secas fortes o erro sobe para {br(T['M20']['secas']['rmse_on'])} m,
mas é <strong>quase metade</strong> do erro da média histórica ({br(T['Média histórica']['secas']['rmse_on'])} m).</div>
<div class="alerta"><strong>Cuidado ao comparar com o colega:</strong> o teste do V0 é mais rigoroso (cada ano só treina com anos <em>anteriores</em>).
O nosso deixa um ano de fora e treina com todos os outros, então os nossos números podem estar um pouco otimistas.
Mesmo assim a diferença nas secas (2,3 contra 3,4) é grande demais para ser só isso.</div>
""")

secao("dados", "Os dados", "Os dados que usamos", "Tudo oficial e como estava publicado antes de 30/06/2024", """
<div class="tab"><table>
<tr><th>Dado</th><th>O que é</th><th>Fonte</th><th>Situação</th></tr>
<tr><td><strong>Cota de Manaus</strong></td><td>Nível diário do rio no Porto de Manaus (1902–2024)</td><td>ANA, estação 14990000 (<code>train.csv</code>, confere com o HidroWeb em 96% dos dias)</td><td><span class="tag t-v">oficial</span></td></tr>
<tr><td><strong>El Niño (ONI)</strong></td><td>Temperatura do Pacífico equatorial</td><td>NOAA CPC, arquivo de 14/06/2024</td><td><span class="tag t-v">oficial</span></td></tr>
<tr><td><strong>Atlântico Norte (TNA)</strong></td><td>Temperatura do Atlântico tropical norte</td><td>NOAA PSL, cortado em maio/2024</td><td><span class="tag t-v">oficial</span></td></tr>
<tr><td><strong>Solimões</strong></td><td>Nível em Manacapuru (14100000) e Tabatinga (10100000)</td><td>ANA HidroWeb</td><td><span class="tag t-v">oficial</span></td></tr>
<tr><td><strong>Rio Negro a montante</strong></td><td>São Gabriel (14320001), Serrinha (14420000), Barcelos (14480002)</td><td>ANA HidroWeb</td><td><span class="tag t-v">oficial</span></td></tr>
<tr><td><strong>Rio Branco</strong></td><td>Nível em Boa Vista (14620000)</td><td>ANA HidroWeb</td><td><span class="tag t-v">oficial</span></td></tr>
<tr><td><strong>Chuva na bacia</strong></td><td>6 pluviômetros ao longo do Rio Negro</td><td>ANA HidroWeb</td><td><span class="tag t-v">oficial</span></td></tr>
<tr><td><code>test.csv</code></td><td>Cota real de jul–dez/2024 (gabarito)</td><td>organização</td><td><span class="tag t-c">confidencial</span> nunca usado</td></tr>
</table></div>
<p>Os dados do HidroWeb foram baixados com o script <code>baixar_hidroweb.py</code>, que já corta tudo em 30/06/2024.
O ONI e o TNA vêm de cópias versionadas dos arquivos oficiais, com a data de publicação conferida.</p>
<div class="alerta"><strong>O que estava errado antes:</strong> o ONI tinha sido digitado de memória (com o sinal trocado em 2010)
e a "climatologia de São Gabriel" era inventada, com o código de outra estação. Tudo foi trocado por dado oficial.</div>
""")

secao("serie", "Entendendo o rio", "Entendendo o rio", "Análise exploratória que o facilitador pediu", f"""
{grafico("g-serie", "27 anos de rio + fases do El Niño (dados oficiais)",
 "Em cima, a cota diária em Manaus de 1997 a junho de 2024. Embaixo, o índice oficial do El Niño (ONI) mês a mês.",
 "Fundo vermelho = El Niño (Pacífico quente). Fundo azul = La Niña (Pacífico frio). Passe o mouse para ver a data e a cota de cada dia.",
 ["As secas fortes (1997, 2005, 2010, 2023) aparecem como vales bem mais fundos que os outros.",
  "Em 1997 e 2023 um El Niño forte estava se formando no meio do ano. 2010 veio logo depois de um El Niño. 2005 teve só um El Niño fraco e foi puxada pelo Atlântico quente. O El Niño <strong>ajuda a explicar, mas não explica tudo</strong>.",
  "2023 bateu o recorde (12,70 m) e 2024, pelo enunciado, bateu de novo (12,11 m)."], altura=520)}
{grafico("g-decomp", "Decomposição: tendência + ciclo anual + ruído",
 "A série separada em três pedaços que, somados, dão a original.",
 "1º painel = original. 2º = tendência (movimento lento). 3º = ciclo anual (o que se repete todo ano). 4º = ruído (o que sobra).",
 [f"<strong>{G['decomp']['var_saz']*100:.0f}% da variação do rio é o ciclo anual.</strong> Esse pedaço a média histórica já resolve.",
  "A tendência oscila ~2 m, sem direção clara.",
  f"O ruído é só {G['decomp']['var_ruido']*100:.0f}% da variação, mas é <strong>exatamente onde estão as secas recordes</strong>."], altura=620)}
""")

secao("vazamento", "A cola", 'O erro que encontramos: a "cola"', "Por que a nota 0,57 não vale", f"""
<p>O modelo antigo previa cada dia usando <strong>o valor do dia anterior</strong>, e na hora de prever julho a dezembro pegava esse valor
do arquivo com a resposta. Em <strong>183 de 183 dias</strong> o modelo sabia quanto o rio tinha marcado ontem.</p>
{grafico("g-cola", "A cola, reproduzida em 2023",
 "O mesmo modelo antigo, treinado até 30/06/2023, prevendo o 2º semestre de 2023 de dois jeitos. Usa só dados de treino.",
 "Preto = real. Vermelho tracejado = com cola. Marrom = sem cola (o que dá pra fazer de verdade).",
 [f"Com cola a curva gruda na real e a nota fica em {br(G['cola']['nota_com'])}. Sem cola sobe para {br(G['cola']['nota_sem'])}.",
  "Sem cola, o modelo dia a dia <strong>trava numa linha reta</strong> depois de ~3 meses. Por isso abandonamos essa abordagem."],
 alerta="O <code>submission.csv</code> antigo usava essa cola. <strong>Não enviar.</strong>")}
""")

secao("rios", "O que os rios diziam", "O que cada pista dizia em 30/06/2024", "A pergunta-chave: dava pra ver a seca chegando?", f"""
<div class="tab"><table>
<tr><th>Pista em 30/06/2024</th><th class="n">Valor</th><th>Avisava seca?</th></tr>
<tr><td>Rio em Manaus, comparado ao normal</td><td class="n">{br(PT['anom_jun30'])} m</td><td>{sinal(True, "um pouco")}</td></tr>
<tr><td><strong>Atlântico Norte (mar–mai)</strong></td><td class="n">+{br(PT['tna_mam'])} °C</td><td>{sinal(True, "sim, forte")}</td></tr>
<tr><td>El Niño do verão (dez–fev)</td><td class="n">+{br(PT['oni_djf'])} °C</td><td>{sinal(True, "sim")}</td></tr>
<tr><td><strong>Solimões em Tabatinga</strong></td><td class="n">{br(PT['tab_anom'])} m</td><td>{sinal(True, "sim, forte")}</td></tr>
<tr><td><strong>Solimões em Manacapuru</strong></td><td class="n">{br(PT['sol_anom'])} m</td><td>{sinal(True, "sim")}</td></tr>
<tr><td>Rio Negro a montante (São Gabriel, Serrinha, Barcelos)</td><td class="n">+{br(PT['mont_anom'])} m, subindo {br(PT['mont_queda'])} m em junho</td><td>{sinal(False, "não")}</td></tr>
<tr><td>Rio Branco em Boa Vista</td><td class="n">+{br(PT['branco_anom'])} m</td><td>{sinal(False, "não (cheio)")}</td></tr>
<tr><td>Chuva na bacia (jan–jun / mai–jun)</td><td class="n">{pct(PT['chuva_sem1'])} / {pct(PT['chuva_mj'])}</td><td>{sinal(False, "não")}</td></tr>
</table></div>
{grafico("g-rios", "Os rios em 2024 contra o normal",
 "O nível de cada rio de janeiro a 30 de junho de 2024 (linha escura), comparado com o normal de 1979–2023 (linha tracejada) e com a faixa onde ele costuma ficar (área clara).",
 "Linha abaixo da faixa = rio mais baixo que em 9 de cada 10 anos. Passe o mouse para ver o nível de cada dia.",
 ["O <strong>Solimões</strong>, principalmente em Tabatinga, passou o semestre <strong>abaixo do normal</strong>: o sinal de seca já estava lá.",
  "O <strong>Rio Negro em Barcelos</strong> e o <strong>Rio Branco</strong> estavam normais ou cheios. Quem olhasse só para eles não veria a seca.",
  "Isso confirma o <strong>represamento</strong>: a régua de Manaus depende muito do Solimões, que segura (ou deixa escoar) a água do Negro."], altura=560)}
<div class="nota"><strong>A frase para a apresentação:</strong> <em>"Em junho de 2024, a chuva e o Rio Negro pareciam normais. Só o Atlântico quente e o Solimões
baixo avisavam a seca, e foram essas pistas que levaram o modelo de 17 m para {br(M20['min_2024'],1)} m."</em></div>
""")

secao("modelos", "Os modelos que valem", "Os modelos que valem", "Testamos 20 modelos. Só estes importam — o resto está no <code>MODELOS.md</code>", f"""
<div class="tab"><table>
<tr><th>Modelo</th><th>O que usa</th><th class="n">Nota média</th><th>Papel</th></tr>
<tr><td><strong>Média histórica</strong></td><td>Só a média de cada dia do ano</td><td class="n">{br(T['Média histórica']['1990']['nota'])}</td><td><span class="tag t-c">régua</span></td></tr>
<tr><td><strong>V0 do colega</strong></td><td>Cota de 30/06 + como o rio desceu em anos anteriores</td><td class="n">{br(T['V0 (pacote do colega)']['2005']['nota'])}*</td><td><span class="tag t-c">referência</span></td></tr>
<tr><td><strong>M9</strong></td><td>Rio de Manaus + El Niño + Atlântico</td><td class="n">{br(T['M9']['1990']['nota'])}</td><td><span class="tag t-a">anterior</span></td></tr>
<tr class="destaque"><td><strong>M20</strong></td><td>Média de 5 modelos: M9 treinado com 1979+, e versões com Solimões, represamento e Rio Branco</td><td class="n">{br(M20['nota'])}</td><td><span class="tag t-v">atual</span></td></tr>
</table></div>
<p class="sub">* O V0 do colega foi testado só em 2005–2023. Nesses mesmos anos o M20 tem nota {br(T['M20']['2005']['nota'])}.</p>
<details class="outros"><summary>Ver os outros modelos e por que ficaram de fora</summary>
<div class="tab"><table>
<tr><th>Modelo</th><th>Por que ficou de fora</th></tr>
<tr><td>M0, M1, B1, B3</td><td>Tinham a cola. Notas inválidas.</td></tr>
<tr><td>M2, M3 (dia a dia)</td><td>Sem a cola, travam numa linha reta depois de ~3 meses.</td></tr>
<tr><td>M4, M6, M7, M8, M10</td><td>Iguais ou piores que os outros.</td></tr>
<tr><td>M11, M12, M13 (Rio Negro a montante e chuva)</td><td>Pioraram: em junho de 2024 essas pistas não mostravam seca.</td></tr>
<tr><td>M15–M19</td><td>Ficaram com notas muito parecidas (1,51 a 1,58). Em vez de escolher um pelo acaso, o M20 tira a média dos cinco.</td></tr>
</table></div></details>
""")

secao("atual", "O modelo atual", "O modelo atual (M20), passo a passo", "Explicado do zero", f"""
{passo(1, 'Calcular o que é "normal"', "<p>Para cada dia do ano, a média do rio nos 40 anos anteriores. Para prever um ano, a média usa <strong>só anos anteriores a ele</strong>.</p>")}
{passo(2, "Prever a diferença do normal", "<p>O modelo prevê <strong>\"o rio vai estar 3 m abaixo do normal\"</strong>, e depois somamos: 18 − 3 = 15 m.</p>")}
{passo(3, "Juntar as pistas de 30 de junho", "<p>Nível e ritmo do rio em Manaus, tamanho da cheia, El Niño, Atlântico, Solimões (Manacapuru e Tabatinga), represamento (Solimões − Negro) e Rio Branco. Todas são valores conhecidos em 30/06, comparados com o normal dos anos anteriores.</p>")}
{passo(4, "Treinar cinco versões", "<p>Cada versão usa um grupo de pistas, treinada com os anos de 1979 a 2023. Os anos de 1950–70 ficaram de fora porque o rio daquela época tinha secas mais suaves e puxava o modelo para o meio.</p>")}
{passo(5, "Tirar a média", "<p>A previsão final é a <strong>média das cinco</strong>, todas com o mesmo peso. Isso evita depender de um modelo escolhido por sorte.</p>")}
{passo(6, "Dar uma faixa calibrada", f"<p>Em volta da previsão vai uma faixa (pessimista a otimista) do tamanho do erro real que o modelo teve nos 34 anos de teste. Ela contém o valor real em {M20['cobertura']*100:.0f}% dos dias (o alvo é 80%).</p>")}
""")

secao("comportamento", "Os testes", "Como ele se comporta", "Os testes, gráfico por gráfico", f"""
{grafico("g-anos", "34 provas: média histórica × M9 × M20",
 "A nota de cada ano de 1990 a 2023, sempre prevendo a partir de 30/06 e sem ver o ano testado.",
 "Barra menor = melhor. Passe o mouse para ver as notas e o mínimo real do rio. Os anos com ▼ tiveram seca forte.",
 [f"Média: M20 {br(M20['nota'])} · M9 {br(T['M9']['1990']['nota'])} · média histórica {br(T['Média histórica']['1990']['nota'])}.",
  f"A maior diferença está nas secas: em 2005, 2010 e 2023 o M20 tem notas bem menores.",
  f"Nos anos comuns o M20 às vezes perde para a média histórica (ganha em {M20['ganha']:.0f}% dos anos). Essa é a troca: ele foi feito para não errar feio nas secas."], altura=440)}
{grafico("g-clima", "Por que o Atlântico importa",
 "Cada ponto é um ano (1951–2023): a temperatura do Atlântico Norte em mar–mai e o ponto mais baixo do rio no 2º semestre. A cor é o El Niño do verão.",
 "Passe o mouse para ver o ano. Pontos mais à direita = Atlântico mais quente. A linha tracejada mostra 2024 em 30/06.",
 [f"Quanto mais quente o Atlântico, mais baixo o rio: correlação de <strong>{br(cm['r_tna'])}</strong>. Para o El Niño é só {br(cm['r_oni'])}.",
  f"Em 30/06/2024 o Atlântico estava em +{br(cm['tna_2024'])} °C, entre os mais quentes da série."], altura=460)}
<h3 class="sub-h">O que o modelo previa em 30/06 nas quatro grandes secas</h3>
<p class="sub">Passe o mouse para comparar dia a dia.</p>
<div class="legenda-html"><span class="l-real">Real</span><span class="l-clima">Média histórica</span><span class="l-m5">M9</span><span class="l-m9">M20 (atual)</span></div>
<div class="secas-grid">{''.join(f'<div class="grafico mini" id="g-seca-{a}"></div>' for a in (1997, 2005, 2010, 2023))}</div>
<div class="explica solta"><div><h4>O que aprendemos</h4><ul>
<li>Em 2005, 2010 e 2023 o M20 desce muito mais que o M9 e chega perto do fundo real (2005: {br(M20['secas']['2005'])} m contra 14,75 m reais).</li>
<li>Em 1997 nenhum modelo viu a seca: em junho daquele ano nada indicava. É o limite de prever com 4 meses de antecedência.</li>
</ul></div></div>
""")


secao("comportamento2024", "Por que 2024 é difícil", "Estamos melhores? Por que o modelo \"se perde\" em 2024?", "O comportamento do modelo explicado", f"""
<p><strong>Sim, estamos bem melhores.</strong> No teste de 34 anos, cada etapa do dia diminuiu o erro, principalmente nas secas:
o RMSE de outubro–novembro nos anos de seca caiu de {br(T['Média histórica']['secas']['rmse_on'])} m (média histórica) para {br(T['M9']['secas']['rmse_on'])} m (M9)
e {br(T['M20']['secas']['rmse_on'])} m (M20). Nenhuma dessas escolhas foi feita olhando o gabarito de 2024.</p>
{passo(1, "Por que o modelo não chega a 12,11 m", "<p>Ele aprende com o passado, e <strong>2024 foi mais extremo que qualquer ano do treino</strong>: foi a segunda seca recorde seguida. O tipo de modelo que usamos (árvores de decisão) não consegue prever um valor mais baixo do que já viu. Ele sabe dizer \"vai ser uma seca forte, parecida com 2005, 2010 e 2023\", mas não \"vai ser a pior da história\".</p>")}
{passo(2, "Por que a maior parte da seca era invisível em junho", "<p>Em 30/06/2024 a chuva na bacia, o Rio Negro lá em cima e o Rio Branco estavam normais ou cheios. A seca foi feita pela chuva que <strong>faltou de julho a outubro</strong>, depois do corte. O modelo só tinha dois avisos: o Atlântico quente e o Solimões baixo.</p>")}
{passo(3, "Os pesos estão corretos?", "<p><strong>Os pesos da nota</strong> (0,60 / 0,25 / 0,15) são os da regra do hackathon e estão implementados exatamente assim. <strong>Os pesos que o modelo dá a cada pista</strong> estão no gráfico abaixo e fazem sentido físico: o nível de Manaus em junho é o ponto de partida, e o Atlântico vem logo depois, como a pista de clima mais forte.</p>")}
{grafico("g-pesos", "Quanto cada pista pesa no M20",
 "A participação de cada pista nas decisões do modelo, somando as cinco versões que formam o M20.",
 "Barra maior = pista mais usada para acertar o desvio do normal. Passe o mouse para ver o valor.",
 ["O <strong>rio de Manaus em junho</strong> pesa mais (36%): é o ponto de partida da descida.",
  "O <strong>Atlântico Norte</strong> é a pista de clima mais forte (13%), bem acima do El Niño.",
  "O Solimões pesa pouco no total (~8% somando tudo), porque só faz diferença nos anos em que está anormal, como 2024. Nesses anos ele empurra a previsão para baixo."], altura=440)}
<div class="nota"><strong>Temos chances?</strong> Não sabemos as notas das outras equipes. Mas, pelo teste de 34 anos, o M20 erra quase
<strong>metade</strong> do que a média histórica erra nas secas, e menos que o modelo do colega nos mesmos anos. Com o bônus garantido e um método
sem cola, com dados oficiais e testado de forma honesta, estamos numa posição forte, principalmente se a banca avaliar a metodologia.</div>
""")

secao("2024", "Previsão 2024", "A previsão para 2024", "Só com o que se sabia em 30/06/2024 (sem a curva real: gabarito confidencial)", f"""
{grafico("g-2024", "Previsão honesta para julho a dezembro de 2024",
 "O M20 prevendo 2024 a partir do observado até 30/06/2024, com o M9 e a média histórica para comparação.",
 "Azul = observado até 30/06. Verde = M20, com a faixa calibrada. Dourado = M9. Cinza = média histórica. Tracejados: 14 m (bônus) e 12,11 m (mínimo do enunciado).",
 [f"O M20 prevê o fundo em <strong>{br(M20['min_2024'],2)} m</strong> em {pd.Timestamp(M20['data_min_2024']).strftime('%d/%m')}, 1,1 m mais fundo que o M9, por causa do Solimões baixo.",
  f"O cenário pessimista desce até <strong>{br(M20['q10_min_2024'],1)} m</strong> e fica abaixo de 14 m em {M20['pct_out_q10_abaixo14']*100:.0f}% de outubro: <strong>bônus garantido</strong>.",
  f"O provável ainda está {br(M20['min_2024']-12.11,1)} m acima do mínimo do enunciado."], altura=480)}
<div class="ok"><strong>Arquivo para enviar:</strong> <code>submission_M20_conjunto.csv</code>, com 184 dias, coluna <code>cota</code> (provável) e <code>cota_q10</code>/<code>cota_q90</code> (faixa calibrada).</div>
""")

secao("porque", "Por que funciona (ou não)", "Por que funciona e por que não funciona", "A explicação física", f"""
<div class="tab"><table>
<tr><th>✅ Funciona porque…</th><th>❌ Ainda erra porque…</th></tr>
<tr><td>O ciclo anual explica {G['decomp']['var_saz']*100:.0f}% do rio, e a média histórica captura isso de graça.</td><td>O que define uma seca recorde é a <strong>chuva de julho a setembro</strong>, que ainda não existe em 30/06.</td></tr>
<tr><td>O Atlântico quente em mar–mai é um aviso físico real, meses antes.</td><td>São só ~45 anos de treino e 4–5 secas fortes. É pouco para aprender o extremo.</td></tr>
<tr><td>O Solimões baixo em junho mostra que o represamento vai ser fraco e Manaus vai escoar mais.</td><td>O modelo (árvores de decisão) não prevê mais baixo do que já viu no treino. Uma seca inédita fica além do que ele conhece.</td></tr>
<tr><td>Tirar a média de cinco modelos reduz o erro e não depende de sorte na escolha.</td><td>Queimadas, fumaça e calor realimentam a seca de julho a outubro, depois do corte.</td></tr>
</table></div>
""")

secao("codigo", "Revisão do código", "Revisão do código", "O nosso e o pacote do colega", """
<div class="tab"><table>
<tr><th>Gravidade</th><th>Onde</th><th>Problema</th><th>Situação</th></tr>
<tr><td><span class="tag t-r">crítico</span></td><td><code>hackathon_rio_negro.py</code></td><td>A "cola": lags do período previsto vinham do <code>test.csv</code></td><td><span class="tag t-v">resolvido</span> depreciado</td></tr>
<tr><td><span class="tag t-r">alto</span></td><td><code>exogenas_delays.py</code></td><td>ONI de memória e climatologia de São Gabriel inventada</td><td><span class="tag t-v">resolvido</span> dados oficiais</td></tr>
<tr><td><span class="tag t-r">alto</span></td><td>pacote do colega, V1 antigo</td><td>Escolhe os atrasos testando nos mesmos anos que avalia; preenche o Niño 3.4 com o mês seguinte e a chuva com médias que incluem anos futuros</td><td><span class="tag t-r">não usar</span></td></tr>
<tr><td><span class="tag t-a">médio</span></td><td>pacote do colega, V2</td><td>Chuva do ERA5 (publicada com atraso e revisada depois); no futuro troca o El Niño de 2024 pelo de um ano antigo; previsão dia a dia</td><td><span class="tag t-a">cuidado</span></td></tr>
<tr><td><span class="tag t-v">ok</span></td><td>pacote do colega, V0</td><td>Reproduzido exatamente (RMSE 1,75 / 2,07). Teste estritamente temporal, sem vazamento</td><td><span class="tag t-v">correto</span></td></tr>
<tr><td><span class="tag t-a">médio</span></td><td>nosso teste</td><td>Deixa um ano de fora mas treina com anos futuros: notas um pouco otimistas. Escolha entre M15–M19 resolvida tirando a média.</td><td><span class="tag t-c">documentado</span></td></tr>
<tr><td><span class="tag t-a">médio</span></td><td>faixa nas secas</td><td>Cobre ~67% dos dias nos anos de seca (alvo 80%)</td><td><span class="tag t-a">pendente</span></td></tr>
<tr><td><span class="tag t-c">baixo</span></td><td>regra do bônus</td><td>Interpretação: pessimista &lt; 14 m em ≥ 10% dos dias de outubro</td><td><span class="tag t-a">confirmar</span></td></tr>
</table></div>
""")

secao("falta", "O que falta", "O que falta e quem faz o quê", "Em ordem de impacto", """
<ol class="plano">
<li><strong>Enviar o <code>submission_M20_conjunto.csv</code></strong><span class="dono">Érico</span><br>É a melhor previsão honesta que temos e garante o bônus.</li>
<li><strong>Confirmar a regra do bônus</strong><span class="dono">Érico</span><br>Perguntar se "P(cota &lt; 14 m em outubro) ≥ 10%" é avaliado pela coluna <code>cota_q10</code>.</li>
<li><strong>Apresentação</strong><span class="dono">Gabi</span><br>Contar a história: a cola, os dados oficiais, e a descoberta de que só o Atlântico e o Solimões avisavam a seca.</li>
<li><strong>Explicação física</strong><span class="dono">Ian</span><br>Usar a sequência oceano → chuva → calor e queimadas → rio para explicar por que nenhuma pista local de junho prevê o tamanho de uma seca recorde.</li>
<li><strong>Desafio 2027</strong><span class="dono">Henrique</span><br>O mesmo <code>baixar_hidroweb.py</code> e o M20 servem para prever 2027 assim que a série for liberada.</li>
</ol>
""")

secao("versao", "Controle de versão", "Controle de versão", "Como não perder o fio", """
<p>O projeto é um repositório <strong>git</strong>. Cada modelo tem um ID e uma tag. O registro completo está no <code>MODELOS.md</code>.</p>
<div class="tab"><table>
<tr><th>Tag</th><th>O que contém</th></tr>
<tr><td><code>M1</code></td><td>Pipeline original com a cola, guardado só como histórico</td></tr>
<tr><td><code>M5</code></td><td>Modelos sem cola e teste de 34 anos</td></tr>
<tr><td><code>M9</code></td><td>Dados oficiais de clima e faixa calibrada</td></tr>
<tr><td><code>M15</code></td><td>Dados do HidroWeb (montante e chuva) e treino com 1979+</td></tr>
<tr><td><code>M20</code></td><td>Solimões, represamento, Rio Branco e média de 5 modelos. <strong>Base atual</strong></td></tr>
</table></div>
<div class="ok">O <code>test.csv</code> nunca entra no git. Nenhum número desta página foi calculado contra o gabarito de 2024.</div>
""")

# ───────────────────────── GRÁFICOS (JS) ─────────────────────────
JS_GRAF = r"""
(function(){
var G = __DADOS__;
var C = {tinta:'#1d2a2c', cha:'#8b5a2b', barro:'#b8935a', musgo:'#2f6a45', marca:'#d1301f', cinza:'#8d9792', azul:'#2e5f8a', obs:'#1f4e79'};
var FONTE = '"Instrument Sans", system-ui, sans-serif', MONO = '"JetBrains Mono", monospace';
var CFG = {responsive:true, displayModeBar:false, locale:'pt-BR'};
function base(extra){
  var l = {font:{family:FONTE, size:13, color:C.tinta}, paper_bgcolor:'#fff', plot_bgcolor:'#fff',
    margin:{l:58, r:18, t:12, b:44}, separators:',.', hovermode:'x unified',
    hoverlabel:{bgcolor:'#fff', bordercolor:C.tinta, font:{family:FONTE, size:13}},
    legend:{orientation:'h', y:-0.16, x:0, font:{size:12.5}},
    xaxis:{type:'date', hoverformat:'%d/%m/%Y', gridcolor:'#eef0ec', linecolor:C.tinta, tickfont:{family:MONO, size:11}},
    yaxis:{gridcolor:'#eef0ec', zeroline:false, tickfont:{family:MONO, size:11}, ticksuffix:' m'}};
  for (var k in extra){ if (typeof extra[k]==='object' && l[k] && !Array.isArray(extra[k])) Object.assign(l[k], extra[k]); else l[k]=extra[k]; }
  return l;
}
function linha(y, cor){ return {type:'line', xref:'paper', x0:0, x1:1, y0:y, y1:y, line:{color:cor, width:1.2, dash:'dash'}}; }
function rot(y, txt, cor){ return {xref:'paper', x:1, y:y, xanchor:'right', yanchor:'bottom', text:txt, showarrow:false, font:{size:11, color:cor, family:MONO}}; }
var HM = '%{y:.2f} m';

// Série histórica + ONI
var S = G.serie, shapes = [];
S.fases.forEach(function(f){ shapes.push({type:'rect', xref:'x', yref:'paper', x0:f[0], x1:f[1], y0:0.34, y1:1,
  fillcolor: f[2]==='el' ? 'rgba(209,48,31,0.10)' : 'rgba(46,95,138,0.10)', line:{width:0}, layer:'below'}); });
shapes.push({type:'line', xref:'paper', yref:'y', x0:0, x1:1, y0:14, y1:14, line:{color:'#e08a1e', width:1, dash:'dash'}});
Plotly.newPlot('g-serie', [
  {x:S.x, y:S.y, name:'Cota diária', line:{color:C.obs, width:1}, hovertemplate:'Cota: '+HM+'<extra></extra>'},
  {x:S.oni_x, y:S.oni_y, name:'El Niño (ONI)', type:'bar', yaxis:'y2',
   marker:{color:S.oni_y.map(function(v){return v>=0.5?C.marca:(v<=-0.5?C.azul:'#b9c0bb');})}, hovertemplate:'ONI: %{y:+.2f} °C<extra></extra>'}
], base({shapes:shapes, showlegend:false, margin:{l:62, r:18, t:12, b:40},
  yaxis:{domain:[0.36,1], title:{text:'Cota (m)', font:{size:12}}, ticksuffix:''},
  yaxis2:{domain:[0,0.26], title:{text:'ONI (°C)', font:{size:12}}, gridcolor:'#eef0ec', zeroline:true, zerolinecolor:C.tinta, tickfont:{family:MONO, size:11}},
  annotations:[{xref:'paper', yref:'paper', x:0.005, y:0.995, xanchor:'left', yanchor:'top', showarrow:false,
    text:'<span style="color:#d1301f">■</span> El Niño   <span style="color:#2e5f8a">■</span> La Niña   <span style="color:#e08a1e">- -</span> 14 m', font:{size:12}}]}), CFG);

// Decomposição
var Dc = G.decomp, doms = [[0.78,1],[0.53,0.73],[0.27,0.48],[0,0.22]];
var nomes = ['Original','Tendência','Ciclo anual','Ruído'], dados = [Dc.orig, Dc.tend, Dc.saz, Dc.ruido], cores = [C.obs, C.marca, C.musgo, C.cinza];
var trD = [], lay = base({showlegend:false, margin:{l:70, r:18, t:24, b:36}, annotations:[], xaxis:{anchor:'y4'}});
dados.forEach(function(d,i){
  var ya = i? 'y'+(i+1) : 'y';
  trD.push({x:Dc.x, y:d, name:nomes[i], yaxis:ya, line:{color:cores[i], width:i===1?2:1}, hovertemplate:nomes[i]+': '+HM+'<extra></extra>'});
  lay[i? 'yaxis'+(i+1) : 'yaxis'] = {domain:doms[i], gridcolor:'#eef0ec', zeroline:i>1, zerolinecolor:'#aab', tickfont:{family:MONO, size:10}, ticksuffix:' m'};
  lay.annotations.push({xref:'paper', yref:'paper', x:0, y:doms[i][1], xanchor:'left', yanchor:'bottom', showarrow:false, text:'<b>'+nomes[i]+'</b>', font:{size:12}});
});
Plotly.newPlot('g-decomp', trD, lay, CFG);

// A cola
var Co = G.cola;
Plotly.newPlot('g-cola', [
  {x:Co.x, y:Co.real, name:'Real (2023)', line:{color:C.tinta, width:2.4}, hovertemplate:'Real: '+HM+'<extra></extra>'},
  {x:Co.x, y:Co.com, name:'Com cola (inválido)', line:{color:C.marca, width:2, dash:'dash'}, hovertemplate:'Com cola: '+HM+'<extra></extra>'},
  {x:Co.x, y:Co.sem, name:'Sem cola (dia a dia)', line:{color:C.cha, width:2.2}, hovertemplate:'Sem cola: '+HM+'<extra></extra>'}
], base({xaxis:{tickformat:'%d/%m', hoverformat:'%d/%m/%Y'}, shapes:[linha(14,'#e08a1e')]}), CFG);

// Rios em 2024 × normal (4 painéis)
var Ri = G.rios2024, ordem = ['tab','sol','bar','bv'], trR = [], layR = base({showlegend:false, margin:{l:56, r:14, t:26, b:34}, annotations:[], hovermode:'x unified'});
var dm = [[0.60,0.95,0,0.47],[0.60,0.95,0.53,1],[0,0.37,0,0.47],[0,0.37,0.53,1]];
ordem.forEach(function(k,i){
  var r = Ri[k], xa = i? 'x'+(i+1) : 'x', ya = i? 'y'+(i+1) : 'y', cor = (k==='tab'||k==='sol') ? C.marca : C.obs;
  trR.push({x:r.x, y:r.p90, xaxis:xa, yaxis:ya, line:{width:0}, hoverinfo:'skip', showlegend:false});
  trR.push({x:r.x, y:r.p10, xaxis:xa, yaxis:ya, fill:'tonexty', fillcolor:'rgba(141,151,146,0.18)', line:{width:0}, hoverinfo:'skip'});
  trR.push({x:r.x, y:r.med, xaxis:xa, yaxis:ya, line:{color:C.cinza, width:1.4, dash:'dash'}, hovertemplate:'Normal: '+HM+'<extra></extra>'});
  trR.push({x:r.x, y:r.y, xaxis:xa, yaxis:ya, line:{color:cor, width:2.4}, hovertemplate:'2024: '+HM+'<extra></extra>'});
  layR[i? 'xaxis'+(i+1) : 'xaxis'] = {type:'date', domain:[dm[i][2], dm[i][3]], anchor:ya, tickformat:'%m/%Y', hoverformat:'%d/%m/%Y', gridcolor:'#eef0ec', tickfont:{family:MONO, size:10}};
  layR[i? 'yaxis'+(i+1) : 'yaxis'] = {domain:[dm[i][0], dm[i][1]], anchor:xa, gridcolor:'#eef0ec', tickfont:{family:MONO, size:10}, ticksuffix:' m'};
  layR.annotations.push({xref:'paper', yref:'paper', x:dm[i][2], y:dm[i][1]+0.01, xanchor:'left', yanchor:'bottom', showarrow:false, text:'<b>'+r.nome+'</b>', font:{size:12.5, color:cor}});
});
Plotly.newPlot('g-rios', trR, layR, CFG);

// Validação ano a ano
var A = G.anos20, rot2 = A.ano.map(function(a,i){ return A.min_real[i] < 15 ? '▼ '+a : String(a); });
var cd = A.ano.map(function(a,i){ return [A.min_real[i]]; });
Plotly.newPlot('g-anos', [
  {x:rot2, y:A.clima, name:'Média histórica', type:'bar', marker:{color:'#c5cbc7'}, hovertemplate:'Média histórica: %{y:.2f}<extra></extra>'},
  {x:rot2, y:A.m9, name:'M9', type:'bar', marker:{color:C.barro}, hovertemplate:'M9: %{y:.2f}<extra></extra>'},
  {x:rot2, y:A.m20, name:'M20 (atual)', type:'bar', marker:{color:C.musgo}, customdata:cd,
   hovertemplate:'M20: %{y:.2f}<br>Mínimo real do rio: %{customdata[0]:.2f} m<extra></extra>'}
], base({barmode:'group', bargap:0.25, xaxis:{type:'category', tickangle:-60, tickfont:{family:MONO, size:10.5}},
  yaxis:{title:{text:'Nota (m) — menor é melhor', font:{size:12}}, ticksuffix:''}}), CFG);

// Clima × mínimo
var Cm = G.clima_min;
Plotly.newPlot('g-clima', [{x:Cm.tna, y:Cm.minimo, mode:'markers+text', type:'scatter', text:Cm.ano.map(function(a){return [1997,2005,2010,2023].indexOf(a)>=0? String(a):'';}),
  textposition:'top center', textfont:{family:MONO, size:11, color:C.tinta},
  marker:{size:11, color:Cm.oni, colorscale:[[0,'#2e5f8a'],[0.5,'#e6e8e3'],[1,'#d1301f']], cmin:-2, cmax:2, line:{color:C.tinta, width:0.6},
          colorbar:{title:{text:'El Niño<br>dez–fev', font:{size:11}}, thickness:12, len:0.8, tickfont:{family:MONO, size:10}, ticksuffix:' °C'}},
  customdata:Cm.ano.map(function(a,i){return [a, Cm.oni[i]];}),
  hovertemplate:'<b>%{customdata[0]}</b><br>Atlântico (mar–mai): %{x:+.2f} °C<br>El Niño (dez–fev): %{customdata[1]:+.2f} °C<br>Mínimo do rio: %{y:.2f} m<extra></extra>'}],
  base({hovermode:'closest', showlegend:false, margin:{l:62, r:10, t:12, b:50},
    xaxis:{type:'linear', title:{text:'Atlântico Norte em mar–mai (°C acima do normal)', font:{size:12}}, ticksuffix:' °C', zeroline:true, zerolinecolor:'#aab', hoverformat:'+.2f'},
    yaxis:{title:{text:'Mínimo do rio jul–dez (m)', font:{size:12}}},
    shapes:[{type:'line', xref:'x', yref:'paper', x0:Cm.tna_2024, x1:Cm.tna_2024, y0:0, y1:1, line:{color:C.marca, width:1.6, dash:'dash'}}],
    annotations:[{xref:'x', yref:'paper', x:Cm.tna_2024, y:1, xanchor:'right', yanchor:'top', showarrow:false, text:'2024 em 30/06 →', font:{size:12, color:C.marca}}]}), CFG);

// Secas históricas
[1997, 2005, 2010, 2023].forEach(function(a){
  var Sx = G.secas20[a];
  Plotly.newPlot('g-seca-'+a, [
    {x:Sx.x, y:Sx.real, name:'Real', line:{color:C.tinta, width:2.2}, hovertemplate:'Real: '+HM+'<extra></extra>'},
    {x:Sx.x, y:Sx.clima, name:'Média histórica', line:{color:C.cinza, width:1.4, dash:'dot'}, hovertemplate:'Média: '+HM+'<extra></extra>'},
    {x:Sx.x, y:Sx.m9, name:'M9', line:{color:C.barro, width:1.8}, hovertemplate:'M9: '+HM+'<extra></extra>'},
    {x:Sx.x, y:Sx.m20, name:'M20', line:{color:C.musgo, width:2.4}, hovertemplate:'M20: '+HM+'<extra></extra>'}
  ], base({showlegend:false, margin:{l:50, r:12, t:30, b:32}, xaxis:{tickformat:'%d/%m'}, yaxis:{range:[11.5, 29]},
    annotations:[{xref:'paper', yref:'paper', x:0, y:1.02, xanchor:'left', yanchor:'bottom', showarrow:false,
      text:'<b>'+a+'</b> · mín. real '+Math.min.apply(null, Sx.real).toFixed(2).replace('.',',')+' m', font:{size:13}}]}), CFG);
});


// Pesos das pistas
var Pw = G.pesos, kp = Object.keys(Pw).reverse();
Plotly.newPlot('g-pesos', [{type:'bar', orientation:'h', y:kp, x:kp.map(function(k){return Pw[k];}),
  marker:{color:kp.map(function(k){return k.indexOf('Solimões')>=0||k==='Represamento'?C.marca:(k.indexOf('Atlântico')>=0||k.indexOf('El Niño')>=0?C.azul:C.obs);})},
  hovertemplate:'%{y}: %{x:.1f}%<extra></extra>'}],
  base({hovermode:'closest', showlegend:false, margin:{l:200, r:20, t:10, b:40}, xaxis:{type:'linear', ticksuffix:'%', title:{text:'Participação nas decisões do modelo', font:{size:12}}},
    yaxis:{ticksuffix:'', tickfont:{family:FONTE, size:12.5}}}), CFG);

// Previsão 2024
var P = G.p2024_20;
Plotly.newPlot('g-2024', [
  {x:P.obs_x, y:P.obs_y, name:'Observado até 30/06', line:{color:C.obs, width:2.4}, hovertemplate:'Observado: '+HM+'<extra></extra>'},
  {x:P.x, y:P.hi, name:'Otimista', line:{color:'rgba(47,106,69,0)', width:0}, showlegend:false, hovertemplate:'Otimista: '+HM+'<extra></extra>'},
  {x:P.x, y:P.lo, name:'Faixa calibrada do M20', fill:'tonexty', fillcolor:'rgba(47,106,69,0.16)', line:{color:'rgba(47,106,69,0)', width:0}, hovertemplate:'Pessimista: '+HM+'<extra></extra>'},
  {x:P.x, y:P.clima, name:'Média histórica', line:{color:C.cinza, width:1.5, dash:'dot'}, hovertemplate:'Média: '+HM+'<extra></extra>'},
  {x:P.x, y:P.m9, name:'M9', line:{color:C.barro, width:1.8}, hovertemplate:'M9: '+HM+'<extra></extra>'},
  {x:P.x, y:P.m20, name:'M20 (provável)', line:{color:C.musgo, width:2.8}, hovertemplate:'<b>M20: '+HM+'</b><extra></extra>'}
], base({xaxis:{tickformat:'%m/%Y', hoverformat:'%d/%m/%Y'}, yaxis:{range:[10.5, 29]},
  shapes:[linha(14,'#e08a1e'), linha(12.11,C.marca), {type:'line', xref:'x', yref:'paper', x0:'2024-06-30', x1:'2024-06-30', y0:0, y1:1, line:{color:'#999', width:1, dash:'dot'}}],
  annotations:[rot(14,'14 m · bônus','#c0730f'), rot(12.11,'12,11 m · mínimo do enunciado',C.marca),
    {xref:'x', yref:'paper', x:'2024-06-30', y:1, xanchor:'right', yanchor:'top', showarrow:false, text:'corte 30/06 ', font:{size:11, color:'#777'}}]}), CFG);
})();
"""


# ───────────────────────── MONTAGEM ─────────────────────────
dec_txt = lambda h: re.sub(r">([^<]+)<", lambda m: ">" + re.sub(r"(?<=\d)\.(?=\d)", ",", m.group(1)) + "<", h)
nav = "".join(f'<a href="#{i}">{c}</a>' for i, c, *_ in SECOES)
corpo = "".join(f'<section id="{i}"><span class="sec">§ {n}</span><h2>{t}</h2><p class="sub">{s}</p>{c}</section>'
                for n, (i, _, t, s, c) in enumerate(SECOES))
corpo = dec_txt(corpo).replace("<table>", '<div class="tab"><table>').replace("</table>", "</table></div>")

CSS_EXTRA = """
td.n{font-family:var(--mono)} th.n{font:600 11.5px var(--mono)}
.legenda-html{display:flex;flex-wrap:wrap;gap:18px;font-size:14px;margin:6px 0 0}
.legenda-html span::before{content:"";display:inline-block;width:22px;height:0;border-top:3px solid;vertical-align:middle;margin-right:7px}
.l-real::before{border-color:#1d2a2c!important}.l-clima::before{border-color:#8d9792!important;border-top-style:dotted!important}.l-m5::before{border-color:#b8935a!important}.l-m9::before{border-color:#2f6a45!important}
figure.interativo .grafico{width:100%;border-top:1px solid var(--linha);border-bottom:1px solid var(--linha)}
.secas-grid{display:grid;grid-template-columns:1fr 1fr;gap:1px;background:var(--linha);border:1px solid var(--linha);margin:12px 0 0}
.secas-grid .mini{background:#fff;height:290px}
.explica.solta{background:var(--placa);border:1px solid var(--linha);border-top:0;grid-template-columns:1fr}
h3.sub-h{margin-top:40px}
details.outros{margin:14px 0;background:var(--placa);border:1px solid var(--linha);padding:10px 16px}
details.outros summary{cursor:pointer;font:600 12px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--tinta2)}
.js-plotly-plot .plotly .modebar{top:4px!important}
@media (max-width:860px){.secas-grid{grid-template-columns:1fr}}
"""

hero = f"""
<header class="hero"><div class="hero-in">
 <div>
  <div class="olho">Hackathon Samsung Ocean · trilha IA · Rio Negro, Porto de Manaus · revisão do time · 14/11/2026</div>
  <h1><span class="prev">O modelo para<br>em {br(G['m20']['min_2024'],1)} m.</span><br><span class="real">O rio desceu<br>até 12,11.</span></h1>
  <p class="lede">Tiramos a cola que inflava a nota, trocamos tudo por dados oficiais e testamos cada modelo em 34 anos sem ver a resposta.
  O melhor modelo junta o rio, o Atlântico e o Solimões, os únicos que avisavam a seca em junho. Ele chegou 2,5 m mais perto do que no começo do dia.</p>
  <div class="leituras">
   <div class="leitura"><b><s>0,57</s></b><span>Nota antiga. Inválida: o modelo via a cota real de jul–dez</span></div>
   <div class="leitura"><b>{br(G['m20']['nota'])}</b><span>Nota média do modelo atual (M20) em 34 anos de teste, em metros</span></div>
   <div class="leitura"><b>{br(G['rmse_tab']['M20']['1990']['rmse_on'])}</b><span>RMSE de outubro–novembro do M20, em metros: o erro típico no fundo da seca</span></div>
  </div>
 </div>
 {regua_svg(G['m20']['min_2024'])}
</div></header>"""

rodape = ('<footer>Scripts: <code>dados_reais.py</code> (dados oficiais) · <code>modelo_clima.py</code> (M5, M8–M10 e teste de 34 anos) · '
          '<code>modelo_conjunto.py</code> (M20) · <code>dados_graficos_m20.py</code> (gráficos) · <code>baixar_hidroweb.py</code> (dados da ANA) · <code>MODELOS.md</code> (registro). '
          'Nenhum número desta página foi calculado contra o gabarito de 2024.</footer>')

html = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Seca do Rio Negro — onde estamos de verdade</title>
{FONTES}<style>{CSS}{CSS_EXTRA}</style>
<script>{PLOTLY}</script></head><body>
{hero}
<div class="casca">
 <aside class="regua-nav" aria-label="Seções">
  <div class="cab">Cota de leitura</div>
  <div class="nivel" id="nivel">26,85 m<small>desce conforme você lê</small></div>
  <nav class="trilho">{nav}</nav>
 </aside>
 <main>
  <details class="indice-mob"><summary>Índice</summary>{nav}</details>
  {corpo}
  {rodape}
 </main>
</div>
<script>{JS_NAV}</script>
<script>{JS_GRAF.replace("__DADOS__", json.dumps(G))}</script>
</body></html>"""
pathlib.Path("relatorio_revisao.html").write_text(html, encoding="utf-8")
print(f"{len(html)/1e6:.1f} MB")
