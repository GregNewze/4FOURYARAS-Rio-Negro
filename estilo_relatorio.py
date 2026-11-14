"""Identidade visual do relatório: régua limnimétrica do Porto de Manaus + águas do Rio Negro.
Usado por montar_relatorio.py."""

import base64 as _b64, pathlib as _pl
_FD = str(_pl.Path(__file__).parent / "fontes")
def _ff(fam, arq, peso, estilo="normal"):
    dado = _b64.b64encode(_pl.Path(arq).read_bytes()).decode()
    return (f"@font-face{{font-family:'{fam}';font-style:{estilo};font-weight:{peso};font-display:swap;"
            f"src:url(data:font/woff2;base64,{dado}) format('woff2')}}")
FONTES = "<style>" + "".join([
    _ff("Big Shoulders Display", f"{_FD}/big-shoulders-display-latin-700-normal.woff2", 700),
    _ff("Big Shoulders Display", f"{_FD}/big-shoulders-display-latin-800-normal.woff2", 800),
    _ff("Instrument Sans", f"{_FD}/instrument-sans-latin-400-normal.woff2", 400),
    _ff("Instrument Sans", f"{_FD}/instrument-sans-latin-700-normal.woff2", 700),
    _ff("Instrument Sans", f"{_FD}/instrument-sans-latin-400-italic.woff2", 400, "italic"),
    _ff("JetBrains Mono", f"{_FD}/jetbrains-mono-latin-400-normal.woff2", 400),
    _ff("JetBrains Mono", f"{_FD}/jetbrains-mono-latin-600-normal.woff2", 600),
]) + "</style>"

CSS = """
:root{
  --agua:#1f150e;      /* Rio Negro: chá escuro */
  --agua2:#2d1f15;
  --cha:#8b5a2b;       /* água rasa contra a luz */
  --barro:#c9a877;     /* Solimões */
  --barro-cl:#efe3cd;
  --papel:#eceee8;     /* papel de levantamento */
  --placa:#ffffff;
  --tinta:#1d2a2c;
  --tinta2:#55625f;
  --linha:#d4d8cf;
  --marca:#d1301f;     /* vermelho da régua */
  --musgo:#2f6a45;
  --display:"Big Shoulders Display",Impact,sans-serif;
  --corpo:"Instrument Sans",system-ui,sans-serif;
  --mono:"JetBrains Mono",ui-monospace,monospace;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important;animation:none!important}}
body{margin:0;background:var(--papel);color:var(--tinta);font:17px/1.65 var(--corpo)}
a{color:var(--cha)}
:focus-visible{outline:3px solid var(--marca);outline-offset:3px;border-radius:2px}
strong{font-weight:700}

/* ── HERO: a régua exposta ── */
.hero{background:var(--agua);color:#f3ece2;position:relative;overflow:hidden}
.hero::after{content:"";position:absolute;inset:auto 0 0 0;height:120px;
  background:repeating-linear-gradient(0deg,rgba(201,168,119,.05) 0 2px,transparent 2px 9px);pointer-events:none}
.hero-in{max-width:1180px;margin:0 auto;padding:64px 28px 72px;display:grid;grid-template-columns:1fr 320px;gap:56px;align-items:center}
.olho{font:600 12.5px/1.4 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--barro)}
.hero h1{font:800 clamp(46px,6vw,88px)/.92 var(--display);text-transform:uppercase;letter-spacing:.005em;margin:18px 0 22px}
.hero h1 .prev{color:#f3ece2}
.hero h1 .real{color:var(--barro)}
.hero .lede{font-size:19px;max-width:560px;color:#d9cfc1;margin:0 0 30px}
.leituras{border-top:1px solid rgba(201,168,119,.35);max-width:560px}
.leitura{display:grid;grid-template-columns:110px 1fr;gap:16px;padding:11px 0;border-bottom:1px solid rgba(201,168,119,.2);align-items:baseline}
.leitura b{font:600 21px var(--mono);color:#f3ece2;font-variant-numeric:tabular-nums}
.leitura b s{color:#8f7f6e;text-decoration-thickness:2px}
.leitura span{font-size:15px;color:#cbbfaf}
.regua-hero{width:100%;height:auto;display:block}

/* ── LAYOUT ── */
.casca{max-width:1180px;margin:0 auto;padding:0 28px;display:grid;grid-template-columns:200px minmax(0,1fr);gap:56px}
main{padding:56px 0 100px;min-width:0}

/* ── RÉGUA DE NAVEGAÇÃO ── */
.regua-nav{position:sticky;top:0;height:100vh;padding:56px 0 40px;display:flex;flex-direction:column}
.regua-nav .cab{font:600 11px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--tinta2);margin-bottom:14px}
.regua-nav .nivel{font:700 30px/1 var(--display);color:var(--cha);margin-bottom:16px;font-variant-numeric:tabular-nums}
.regua-nav .nivel small{font:400 12px var(--mono);color:var(--tinta2);display:block;margin-top:4px}
.trilho{position:relative;flex:1;border-left:2px solid var(--tinta);padding-left:16px;display:flex;flex-direction:column;justify-content:space-between}
.trilho::before{content:"";position:absolute;left:-2px;bottom:0;width:8px;height:var(--agua-h,100%);
  background:var(--cha);transition:height .25s ease-out}
.trilho a{position:relative;font-size:13.5px;line-height:1.25;color:var(--tinta2);text-decoration:none;padding:2px 0}
.trilho a::before{content:"";position:absolute;left:-16px;top:50%;width:10px;border-top:2px solid var(--tinta)}
.trilho a:nth-child(odd)::before{border-color:var(--marca)}
.trilho a:hover{color:var(--tinta)}
.trilho a.ativo{color:var(--tinta);font-weight:700}
.trilho a.ativo::before{width:14px;border-top-width:3px}
.indice-mob{display:none}

/* ── TIPOGRAFIA DE SEÇÃO ── */
section{scroll-margin-top:16px}
h2{font:700 40px/1.02 var(--display);text-transform:uppercase;margin:0 0 6px;letter-spacing:.005em}
section+section{margin-top:84px}
.sec{display:block;font:600 12px var(--mono);letter-spacing:.1em;color:var(--marca);margin-bottom:6px}
.sub{color:var(--tinta2);margin:0 0 22px;font-size:16px}
h3{font:700 24px/1.1 var(--display);text-transform:uppercase;margin:4px 0 14px}
h4{font:700 17px/1.3 var(--corpo);margin:0 0 4px}
p{margin:12px 0;max-width:72ch}
code{font:13.5px var(--mono);background:#e0e3db;padding:1px 5px;border-radius:3px}

/* ── BLOCOS DE TEXTO ── */
.veredito{display:grid;grid-template-columns:1fr 1fr;gap:0;margin:8px 0 18px;border:1.5px solid var(--tinta)}
.veredito>div{padding:20px 22px;font-size:16px}
.veredito>div+div{border-left:1.5px solid var(--tinta)}
.veredito h4{font:700 22px var(--display);text-transform:uppercase;margin-bottom:8px}
.v-sim h4{color:var(--musgo)} .v-nao h4{color:var(--marca)}
.nota,.ok,.alerta,.analogia{padding:14px 18px;margin:18px 0;font-size:16px;max-width:none;border-left:4px solid}
.nota{background:var(--placa);border-color:var(--tinta)}
.ok{background:#e3eee5;border-color:var(--musgo)}
.alerta{background:#f8e4df;border-color:var(--marca)}
.analogia{background:var(--barro-cl);border-color:var(--barro)}
.formula{font:14.5px/1.9 var(--mono);background:var(--agua);color:#efe6d8;padding:18px 22px;overflow-x:auto;margin:16px 0}
.formula strong{color:var(--barro)}

/* passos: sequência real, marcador de régua */
.passo{display:grid;grid-template-columns:44px 1fr;gap:18px;padding:16px 0;border-top:1px solid var(--linha)}
.passo .num{width:44px;height:44px;display:flex;align-items:center;justify-content:center;
  font:700 22px var(--display);color:#fff;background:var(--cha)}
.passo h4{font-size:18px;margin-top:2px} .passo p{margin:6px 0;font-size:16px}

.pistas{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:1px;background:var(--linha);border:1px solid var(--linha);margin:14px 0 18px}
.pista{background:var(--placa);padding:16px 18px;font-size:15px}
.pista b{display:block;font-size:16px;margin-bottom:2px}
.pista code{font-size:12px}
.pista .v{display:block;margin-top:8px;font:600 15px var(--mono);color:var(--cha)}

/* conta da nota: comprovante */
.conta{display:grid;grid-template-columns:auto 1fr auto;gap:8px 18px;background:var(--placa);border:1.5px dashed var(--tinta2);
  padding:18px 22px;font:14.5px var(--mono);max-width:640px;margin:16px 0}
.conta>span:nth-child(3n){text-align:right;font-weight:600}
.conta .t{grid-column:1/-1;border-top:2px solid var(--tinta);margin-top:6px;padding-top:8px;display:flex;justify-content:space-between;font-weight:600;font-size:16px}

/* ── TABELAS ── */
.tab{overflow-x:auto;margin:16px 0}
table{width:100%;border-collapse:collapse;background:var(--placa);font-size:15px}
th,td{padding:10px 14px;text-align:left;border-bottom:1px solid var(--linha);vertical-align:top}
th{font:600 11.5px var(--mono);letter-spacing:.07em;text-transform:uppercase;color:var(--tinta2);background:var(--barro-cl);border-bottom:1.5px solid var(--tinta)}
td.n{font-family:var(--mono);font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}
tr.destaque td{background:#e3eee5;font-weight:700}
.tag{display:inline-block;font:600 11px var(--mono);letter-spacing:.04em;text-transform:uppercase;padding:2px 7px;white-space:nowrap;border:1.5px solid}
.t-r{color:var(--marca);border-color:var(--marca)} .t-a{color:#8a5a12;border-color:#c48a2c}
.t-v{color:var(--musgo);border-color:var(--musgo)} .t-c{color:var(--tinta2);border-color:#9aa39f}

/* ── PRANCHAS (figuras) ── */
figure{margin:28px 0;background:var(--placa);border:1px solid var(--linha)}
.prancha-cab{display:flex;justify-content:space-between;gap:12px;align-items:baseline;padding:14px 20px 0;font:600 11.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--tinta2)}
.prancha-cab b{color:var(--marca)}
figure h3{padding:4px 20px 0;margin:6px 0 12px}
figure img{width:100%;height:auto;display:block;border-top:1px solid var(--linha);border-bottom:1px solid var(--linha)}
.explica{display:grid;grid-template-columns:1fr 1fr 1.35fr;gap:22px;padding:18px 20px 20px}
.explica h4{font:600 11.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--tinta2);margin-bottom:6px}
.explica p,.explica ul{margin:0;font-size:15px} .explica ul{padding-left:18px} .explica li{margin-bottom:6px}
figure .alerta{margin:0 20px 20px}

.dono{font:600 11px var(--mono);letter-spacing:.05em;text-transform:uppercase;color:#fff;background:var(--cha);padding:2px 8px;margin-left:8px;vertical-align:2px}
ol.plano{padding-left:22px} ol.plano li{margin-bottom:16px;padding-left:4px} ol.plano li::marker{font:700 18px var(--display);color:var(--cha)}
footer{margin-top:64px;padding-top:18px;border-top:1.5px solid var(--tinta);font-size:14px;color:var(--tinta2)}

/* ── RESPONSIVO ── */
@media (max-width:1100px){
  .casca{grid-template-columns:1fr;gap:0}
  .regua-nav{display:none}
  .indice-mob{display:block;margin:0 0 36px;background:var(--placa);border:1px solid var(--linha);padding:12px 18px}
  .indice-mob summary{font:600 12px var(--mono);letter-spacing:.08em;text-transform:uppercase;cursor:pointer}
  .indice-mob a{display:block;padding:4px 0;font-size:15px;color:var(--tinta)}
}
@media (max-width:860px){
  .hero-in{grid-template-columns:1fr;gap:34px;padding:44px 22px 52px}
  .regua-hero{max-width:300px;margin:0 auto}
  .explica{grid-template-columns:1fr}
  .veredito{grid-template-columns:1fr} .veredito>div+div{border-left:0;border-top:1.5px solid var(--tinta)}
  h2{font-size:32px}
  .casca{padding:0 18px}
}
"""

JS = """
(function(){
  var secs=[].slice.call(document.querySelectorAll('main section[id]'));
  var links={}; [].forEach.call(document.querySelectorAll('.trilho a'),function(a){links[a.getAttribute('href').slice(1)]=a});
  var trilho=document.querySelector('.trilho'), nivel=document.getElementById('nivel');
  function atualiza(){
    var h=document.documentElement, max=h.scrollHeight-h.clientHeight, p=max>0?Math.min(1,Math.max(0,h.scrollTop/max)):0;
    // a leitura "desce o rio": de 26,85 m (cheia de 30/06/2024) até 12,11 m
    var cota=26.85-p*(26.85-12.11);
    if(trilho) trilho.style.setProperty('--agua-h',((cota-10)/20*100).toFixed(1)+'%');
    if(nivel) nivel.firstChild.nodeValue=cota.toFixed(2).replace('.',',')+' m';
    var atual=null; secs.forEach(function(s){ if(s.getBoundingClientRect().top<window.innerHeight*0.35) atual=s.id; });
    for(var k in links) links[k].classList.toggle('ativo',k===atual);
  }
  window.addEventListener('scroll',atualiza,{passive:true}); atualiza();
})();
"""


def regua_svg(prev=16.8):
    """Régua limnimétrica 10–30 m: água no mínimo real (12,11) e a linha da previsão (16,8)."""
    H, top, x0, w = 640, 20, 70, 74
    y = lambda v: top + (30 - v) / 20 * H
    s = [f'<svg class="regua-hero" viewBox="0 0 320 {H+50}" role="img" '
         'aria-label="Régua do rio de 10 a 30 metros. A água está em 12,11 metros, o mínimo real de 2024. '
         f'A previsão do modelo para em {str(round(prev,1)).replace(".",",")} metros, {str(round(prev-12.11,1)).replace(".",",")} metros acima.">',
         '<defs><pattern id="hach" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         '<line x1="0" y1="0" x2="0" y2="7" stroke="#d1301f" stroke-width="2.2" opacity=".55"/></pattern><linearGradient id="agua" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9a6533"/><stop offset=".45" stop-color="#5a3a1f"/><stop offset="1" stop-color="#1f150e"/></linearGradient></defs>',
         f'<rect x="{x0}" y="{top}" width="{w}" height="{H}" fill="#f6f2ea"/>']
    # marcas em "E" da régua: decímetros, metros alternando preto/vermelho
    for i in range(0, 201):
        v = 30 - i * 0.1
        yy = y(v)
        cor = "#d1301f" if int(round(v - 0.05)) % 2 else "#1d2a2c"
        if i % 10 == 0:
            s.append(f'<rect x="{x0}" y="{yy-1.6:.1f}" width="{w}" height="3.2" fill="{cor}"/>')
            if v > 10.01:
                s.append(f'<text x="{x0-10}" y="{yy+7:.1f}" text-anchor="end" font-family="\'Big Shoulders Display\',Impact,sans-serif" '
                         f'font-weight="700" font-size="22" fill="#c9a877">{int(round(v))}</text>')
        elif i % 2 == 0:
            s.append(f'<rect x="{x0}" y="{yy-1.2:.1f}" width="{w*0.42 if i%10!=5 else w*0.7:.0f}" height="2.4" fill="{cor}"/>')
    # faixa entre previsão e real
    s.append(f'<rect x="{x0}" y="{y(prev):.1f}" width="{w}" height="{y(12.11)-y(prev):.1f}" fill="url(#hach)"/>')
    # água (até 12,11)
    yw = y(12.11)
    onda = " ".join(f"Q{k*20+10} {yw-5 if k%2==0 else yw+5:.1f} {k*20+20} {yw:.1f}" for k in range(16))
    s.append(f'<path d="M0 {yw:.1f} {onda} L320 {top+H+50} L0 {top+H+50}Z" fill="url(#agua)" opacity=".93"/>')
    # linha da previsão
    s.append(f'<line x1="{x0-18}" x2="{x0+w+18}" y1="{y(prev):.1f}" y2="{y(prev):.1f}" stroke="#f3ece2" stroke-width="2.5" stroke-dasharray="7 5"/>')
    # rótulos à direita
    def rot(v, t1, t2, cor="#f3ece2", dy=0):
        yy = y(v) + dy
        s.append(f'<line x1="{x0+w}" x2="{x0+w+14}" y1="{y(v):.1f}" y2="{yy:.1f}" stroke="{cor}" stroke-width="1.5"/>')
        s.append(f'<text x="{x0+w+18}" y="{yy-3:.1f}" font-family="\'JetBrains Mono\',monospace" font-size="13" font-weight="600" fill="{cor}">{t1}</text>')
        s.append(f'<text x="{x0+w+18}" y="{yy+13:.1f}" font-family="\'Instrument Sans\',sans-serif" font-size="12" fill="#cbbfaf">{t2}</text>')
    rot(26.85, "26,85 m", "cheia em 30/06/2024", "#c9a877")
    perto = abs(prev - 14.0) < 1.2
    rot(prev, f"{prev:.1f} m".replace(".", ","), "onde o modelo para", dy=-18 if perto else 0)
    rot(14.0, "14 m", "limiar do bônus", "#e8a091", dy=10 if perto else 6)
    rot(12.11, "12,11 m", "mínimo real 2024", "#f3ece2", dy=-4 if perto else -14)
    mid = (y(prev) + y(12.11)) / 2
    s.append(f'<text x="{x0+w/2}" y="{mid+8:.1f}" text-anchor="middle" font-family="\'Big Shoulders Display\',Impact,sans-serif" font-weight="800" '
             f'font-size="30" fill="#1d2a2c" stroke="#f6f2ea" stroke-width="5" paint-order="stroke">{f"{prev-12.11:.1f}".replace(".", ",")} m</text>')
    s.append('</svg>')
    return "".join(s)
