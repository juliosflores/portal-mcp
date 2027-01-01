"""Desenha as imagens do README. Sao desenhos feitos com a arte e os textos em ingles do app, nunca foto de tela.

Uso: .venv/Scripts/python docs/imagens/desenhar.py   (precisa do Chrome; os numeros mostrados sao de exemplo)
As cores, medidas e frases acompanham painel/src: Visual, Painel, Treino e Medidor. Mudou la, mude aqui.
"""

import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

AQUI = Path(__file__).resolve().parent
RES = AQUI.parents[1] / "painel" / "res"
ARTE = RES / "drawable-nodpi"
CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"
CINZA, AZUL, CLARO = "#b4bfd0", "#4da3ff", "#fff"


def icone(nome: str, lado: int, cor: str = CLARO) -> str:
    """O icone do proprio app, de vetor do Android para SVG."""
    partes = []
    for p in re.findall(r"<path [^>]*>", (RES / "drawable" / f"i_{nome}.xml").read_text(encoding="utf-8")):
        a = dict(re.findall(r'android:(\w+)="([^"]*)"', p))
        partes.append(
            f'<path d="{a["pathData"]}" fill="{cor if "fillColor" in a else "none"}" fill-opacity="{a.get("fillAlpha", 1)}" '
            f'stroke="{cor if "strokeColor" in a else "none"}" stroke-width="{a.get("strokeWidth", 0)}" '
            'stroke-linecap="round" stroke-linejoin="round"/>'
        )
    return f'<svg width="{lado}" height="{lado}" viewBox="0 0 24 24" style="flex:none">{"".join(partes)}</svg>'


CSS = f"""
*{{box-sizing:border-box;margin:0}} body{{width:100vw;height:100vh;overflow:hidden;background:#05070c;color:{CLARO};font-family:Roboto,'Segoe UI',sans-serif}}
.tela{{width:1280px;height:720px;padding:14px 28px;display:flex;flex-direction:column;background:url({(ARTE / "fundo.jpg").as_uri()}) center/cover;position:relative}}
.f{{display:flex;align-items:center}} .c{{display:flex;flex-direction:column}} .g{{flex:1}} .cz{{color:{CINZA}}}
.k{{background:linear-gradient(#303540e6,#141923d9);border:1px solid #ffffff26;border-radius:22px}}
.on{{background:linear-gradient(#2c61b8,#0f4cae);border:1.6px solid #6fc0ff}} .on .cz{{color:#d6e6ff}}
.aba{{display:flex;align-items:center;gap:8px;height:42px;padding:0 16px 0 14px;border-radius:20px;font-size:16px;color:{CINZA}}}
.aba.on{{color:#fff}} .lr{{border:1px solid #ffffff66;border-radius:6px;padding:2px 7px;font-size:12px;color:{CINZA};margin:0 6px}}
.peq{{display:flex;align-items:center;gap:8px;height:44px;border-radius:22px;padding:0 22px 0 18px;margin-left:14px;color:#8fc7ff;background:#2f7fe655;border:1px solid #ffffff26}}
.bt{{display:flex;align-items:center;justify-content:center;gap:10px;height:48px;border-radius:16px;font-size:16px;background:linear-gradient(#ffffff30,#ffffff1a);border:1px solid #ffffff26}}
.cl{{background:linear-gradient(#fff,#dbe3f1);color:#05070c}}
.bar{{flex:1;height:4px;border-radius:2px;margin:0 18px;background:#ffffff40;position:relative}} .bar i{{display:block;height:4px;border-radius:2px;background:{AZUL}}}
.bar b{{position:absolute;top:-7px;width:18px;height:18px;border-radius:9px;background:#fff;margin-left:-9px}}
canvas{{display:block}}
"""


def topo(ativa: int) -> str:
    abas = [("casa", "Home"), ("jogar", "Play"), ("controle", "Controls"), ("atividade", "Activity")]
    meio = "".join(
        f'<div class="aba{" on" if i == ativa else ""}">{icone(d, 22, CLARO if i == ativa else CINZA)}{n}</div>'
        for i, (d, n) in enumerate(abas)
    )
    return (
        f'<div class="f" style="padding:0 6px 8px"><img src="{(AQUI.parents[1] / "painel/arte/icone-pequeno.png").as_uri()}" width="40">'
        f'<b style="font-size:20px;font-weight:600;margin:0 20px 0 12px">Portal MCP</b><span class="lr">L1</span>{meio}<span class="lr">R1</span>'
        f'<div class="g"></div><div class="peq" style="margin-right:18px">{icone("idioma", 22, "#8fc7ff")}English</div>'
        '<span style="font-size:22px">20:45</span></div>'
    )


def deitado(desenho: str, nome: str, detalhe: str, ativo: bool = False) -> str:
    letra = 17 if len(nome) > 15 else 22
    return (
        f'<div class="k f g{" on" if ativo else ""}" style="margin:6px;padding:10px 18px">{icone(desenho, 34)}<div style="margin-left:16px">'
        f'<div style="font-size:{letra}px">{nome}</div><div class="cz" style="font-size:14px">{detalhe}</div></div></div>'
    )


def quadro(desenho: str, nome: str, valor: str, detalhe: str, ativo: bool = False) -> str:
    return (
        f'<div class="k g{" on" if ativo else ""}" style="margin:6px;padding:12px 18px"><div class="f cz" style="font-size:15px;gap:10px">'
        f'{icone(desenho, 28)}{nome}</div><div style="font-size:22px;margin-top:4px">{valor}</div>'
        f'<div class="cz" style="font-size:14px">{detalhe}</div></div>'
    )


def inicio(altura: int, filme_ligado: bool = True) -> str:
    return (
        f'<div class="tela" style="height:{altura}px">{topo(0)}<div class="f g" style="align-items:stretch">'
        '<div class="k f" style="flex:1.75;margin:6px;padding:16px 24px"><div class="g"><div style="font-size:30px">Ready to play</div>'
        '<div class="cz" style="font-size:16px;margin:4px 0 14px">Controls, battery and Wi-Fi look good.</div>'
        f'<div class="bt cl" style="width:212px">{icone("certo", 22, "#05070c")}See the checklist</div></div>'
        '<canvas class="portal" data-modo="bateria" width="948" height="471" style="width:316px;height:157px"></canvas></div>'
        f'<div class="c g">{deitado("jogar", "Play", "Brightness 100%, screen 30 min")}'
        f'{deitado("filme", "Movie", "On. Tap to restore" if filme_ligado else "Brightness 50%, screen 1 h", filme_ligado)}{deitado("folha", "Save power", "Brightness 30%, screen 1 min")}</div></div>'
        f'<div class="f">{quadro("wifi", "Wi-Fi", "Great", "5 GHz  ·  channel 40", True)}{quadro("rede", "Tailscale", "Off", "Hold to open the app")}'
        f'{quadro("lua", "Sleep timer", "Pauses at 22:15", "Tap for more time", True)}{quadro("bluetooth", "Bluetooth", "No headphones", "Tap to connect")}</div>'
        f'<div class="k c" style="width:112px;margin:6px;padding:10px 6px 8px;align-items:center;border-radius:18px;font-size:13px;gap:6px">{icone("pc", 44)}Debugging</div></div>'
    )


def barra(desenho: str, n: int) -> str:
    return (
        f'<div class="k f" style="margin:6px;padding:0 18px;height:58px">{icone(desenho, 26)}<div class="bar"><i style="width:{n}%"></i>'
        f'<b style="left:{n}%"></b></div><span style="font-size:15px;width:46px;text-align:right">{n}%</span></div>'
    )


def jogar() -> str:
    itens = [
        "Controls are responding",
        "Battery at 82%, about 5 h 20",
        "Temperature is fine: 31 °C",
        "Wi-Fi is good for streaming",
        "84.2 GB free",
        "Screen stays on for 30 min",
    ]
    lista = "".join(
        f'<div class="f g" style="margin-top:6px;padding:0 10px;border-radius:12px;font-size:16px;gap:14px;background:#ffffff{"00" if i in (2, 5) else "12"}">'
        f"{icone('certo', 28, AZUL)}{t}</div>"
        for i, t in enumerate(itens)
    )
    fila = '<div class="f g" style="align-items:stretch">'
    return (
        f'<div class="tela">{topo(1)}<div class="f g" style="align-items:stretch"><div class="k c" style="flex:1.1;margin:6px;padding:16px 24px 14px">'
        f'<div style="font-size:22px">Before you play</div>{lista}</div><div class="c g">{barra("brilho", 70)}{barra("volume", 55)}'
        f"{fila}{deitado('lua', 'Screen turns off in', '30 min', True)}{deitado('controle', 'Controls', 'Buttons and sticks')}</div>"
        f"{fila}{deitado('vibrar', 'Rumble', 'Triggers and motion')}{deitado('toque', 'Touchscreen', 'Finds dead areas')}</div>"
        f"{fila}{deitado('volume', 'Sound', 'Delay and both sides')}{deitado('bateria', 'Battery', 'Charge and cable test')}</div></div></div></div>"
    )


def controles() -> str:
    return (
        '<div class="tela"><div class="f"><div class="f" style="width:44px;height:44px;border-radius:22px;background:#ffffff2b;'
        f'justify-content:center;margin-right:16px">{icone("voltar", 22)}</div>{icone("controle", 30)}<span style="font-size:26px;margin-left:12px">Controls</span>'
        '<div class="g"></div><span class="cz" style="font-size:15px">11 of 16 buttons responded</span>'
        f'<div class="peq">{icone("vibrar", 22, "#8fc7ff")}Rumble and triggers</div><div class="peq">{icone("alvo", 22, "#8fc7ff")}Calibrate</div></div>'
        '<canvas class="portal" data-modo="teste" width="2100" height="1060" style="width:1050px;height:530px;margin:12px auto 4px"></canvas>'
        '<div style="text-align:center;font-size:15px;margin:2px 0 8px;white-space:pre">Left: average error 6% (up to 10% is normal), shortest reach: up (91%)'
        "     Right: average error 5% (up to 10% is normal), shortest reach: left (93%)</div>"
        f'<div class="k f" style="height:50px;padding:0 18px;font-size:16px;color:#7f8a9c;gap:28px">{icone("teclado", 24, "#8fc7ff")}'
        "Tap here and type to test the keyboard</div></div>"
    )


def filme() -> str:
    def opcao(desenho: str, texto: str) -> str:
        return f'<div class="bt" style="margin-top:10px">{icone(desenho, 22)}{texto}</div>'

    return (
        f'<div style="position:relative;width:1280px;height:720px"><div style="opacity:.16;filter:blur(3px)">{inicio(720, False)}</div>'
        '<div style="position:absolute;left:340px;top:142px;width:600px;padding:22px 26px 24px;border-radius:26px;background:#10151f;border:1px solid #ffffff26">'
        f'<div class="f" style="font-size:24px;gap:12px;margin-bottom:8px">{icone("filme", 32)}Movie mode</div><div style="margin:0 -6px">{barra("brilho", 50)}</div>'
        f"{opcao('folha', 'Android Battery Saver: off. Tap to open')}{opcao('bluetooth', 'No wireless headphones? Turn off Bluetooth')}"
        f"{opcao('rede', 'Pause Tailscale. The PC loses that connection')}"
        f'<div class="f" style="margin-top:22px;gap:14px"><div class="bt" style="width:150px">Cancel</div><div class="bt cl g">{icone("filme", 22, "#05070c")}Turn on</div></div></div></div>'
    )


def capa() -> str:
    # O vidro do desenho vai de (427, 153) a (1507, 717) em portal_base.png, que mede 1935 x 960.
    larg, esq, alto = 1380, 110, 252
    k = larg / 1935
    vidro = 1080 * k
    return (
        f'<div style="position:relative;width:1600px;height:960px;background:url({(ARTE / "fundo.jpg").as_uri()}) center/cover">'
        '<div style="text-align:center;padding-top:44px;font-size:104px;font-weight:600;line-height:1.1">Portal MCP</div>'
        '<div style="text-align:center;font-size:42px;color:#cfe3ff">Tools for a PlayStation Portal running Android</div>'
        f'<div style="position:absolute;left:{esq}px;top:{alto}px"><canvas class="portal" data-modo="vazio" width="{larg}" height="{round(960 * k)}"></canvas>'
        f'<div style="position:absolute;left:{427.5 * k}px;top:{153 * k}px;width:{vidro}px;height:{564 * k}px;overflow:hidden;border-radius:9px">'
        f'<div style="width:1280px;transform:scale({vidro / 1280});transform-origin:0 0">{inicio(669)}</div></div></div></div>'
    )


# O mesmo desenho de painel/src/Medidor.java, so com o que aparece parado.
JS = """
const B=new Image,T=new Image,AZ='#4da3ff',FO='#1f8bff';
const L1=[[40.6,-19],[40.6,-23],[40.6,-24.5,41.5,-25.1,43,-25.1],[50.5,-25.5,57.4,-23.6,60.6,-14.6],[60.9,-13.6,60,-12.6,59,-13],[54,-19,48,-19.6,40.6,-19]],
L2=[[41.8,-23.5],[41.8,-28],[41.8,-29.6,42.8,-30.3,44.4,-30.3],[51.4,-30.3,56.4,-28.2,59.5,-22],[60.1,-20.7,59.3,-19.6,58,-19.9],[52,-22.6,47,-23.5,41.8,-23.5]];
function desenhar(e){
 const c=e.getContext('2d'),m=e.dataset.modo,u=e.width/129,cx=e.width/2,cy=m=='vazio'?457.5/15*u:e.height/2-1.5*u;
 const circ=(x,y,r)=>{c.beginPath();c.arc(x,y,r,0,7)}, halo=(x,y,r,k)=>{c.fillStyle=k;c.globalAlpha=.13;for(let n=4;n>0;n--){circ(x,y,r+n*.65*u);c.fill()}c.globalAlpha=1};
 const texto=(s,x,y,t,k,p='400')=>{c.fillStyle=k;c.textAlign='center';c.font=`${p} ${t*u}px Roboto,'Segoe UI'`;c.fillText(s,x,y)};
 const forma=(s,f)=>{c.beginPath();f.forEach((o,i)=>{const q=o.map((v,k)=>k%2?cy+v*u:cx+s*v*u);i?(q.length==2?c.lineTo(...q):c.bezierCurveTo(...q)):c.moveTo(...q)});c.closePath()};
 c.save();c.translate(cx,cy+20*u);c.scale(1,.24);const g=c.createRadialGradient(0,0,0,0,0,40*u);g.addColorStop(0,'#2f8bff88');g.addColorStop(1,'#2f8bff00');c.fillStyle=g;circ(0,0,40*u);c.fill();c.restore();
 c.drawImage(B,cx-64.5*u,cy-30.5*u,129*u,64*u);
 const on=m=='teste', R2=.64;
 if(on){c.save();forma(1,L2);c.strokeStyle=AZ;c.globalAlpha=.14;for(let n=4;n>0;n--){c.lineWidth=n*.7*u;c.stroke()}c.globalAlpha=.95;c.clip();
  // o L1 e a pega ficam na frente do R2
  const o=new Path2D;o.rect(0,0,e.width,e.height);c.fillStyle=FO;c.fillRect(0,cy+(-22.5-7.8*R2)*u,e.width,99*u);c.restore();
  c.save();forma(1,L1);c.clip();c.drawImage(B,cx-64.5*u,cy-30.5*u,129*u,64*u);c.restore();}
 for(const s of[-1,1]){texto(s<0?'L2':on?'64%':'R2',cx+s*48.5*u,cy-26.6*u,2.3,on&&s>0?'#fff':'#3c475b','700');texto(s<0?'L1':'R1',cx+s*48.5*u,cy-22*u,2.3,'#3c475b','700')}
 if(m=='bateria'){texto('82%',cx,cy+2*u,17,'#fff','300');texto('battery',cx,cy+8.4*u,5,'#b4bfd0');
  c.fillStyle='#ffffff33';c.beginPath();c.roundRect(cx-28*u,cy+11.5*u,56*u,1.8*u,u);c.fill();c.fillStyle=AZ;c.beginPath();c.roundRect(cx-28*u,cy+11.5*u,56*.82*u,1.8*u,u);c.fill()}
 const H=on?[.62,-.58,0,0]:[0,0,0,0];
 if(on){
  texto('✕',cx,cy-7.2*u,4.4,'#fff');texto('Previous   L1 · 212 ms',cx,cy-2.6*u,1.9,'#b4bfd0');
  texto('X +0.62   Y -0.58',cx,cy+1.6*u,1.9,AZ);texto('Z +0.00   RZ +0.00',cx,cy+4.2*u,1.9,AZ);
  [0,1].forEach(n=>{const X=cx+(n?26.3:-26.3)*u,Y=cy+5.6*u,r=6.3*u,h=H[n*2],v=H[n*2+1];
   c.fillStyle='#ffffff14';circ(X,Y,r*1.18);c.fill();c.strokeStyle='#ffffff88';c.lineWidth=.18*u;circ(X,Y,r);c.stroke();
   c.strokeStyle='#ffffff22';c.beginPath();c.moveTo(X-r,Y);c.lineTo(X+r,Y);c.moveTo(X,Y-r);c.lineTo(X,Y+r);c.stroke();circ(X,Y,r/2);c.stroke();
   c.strokeStyle='#35d39a';c.lineWidth=.5*u;c.beginPath();for(let i=0;i<=72;i++){const a=i*Math.PI/36,q=r*(1.02+.06*Math.cos(4*a+Math.PI)-.06*Math.max(0,n?-Math.cos(a):-Math.sin(a)));c.lineTo(X+Math.cos(a)*q,Y+Math.sin(a)*q)}c.stroke();
   if(h)halo(X+h*r,Y+v*r,.8*u,AZ);c.fillStyle='#fff';circ(X+h*r,Y+v*r,.8*u);c.fill();
   texto((n?'Right ':'Left ')+Math.round(Math.hypot(h,v)*100)+'%',X,Y+r*1.18+2.6*u,2,'#b4bfd0')});
  const X=cx+51*u,Y=cy-3.4*u,s=.84*u;halo(X,Y,2.25*u,'#3f86ff');c.fillStyle='#3f86ff';circ(X,Y,2.16*u);c.fill();c.strokeStyle='#fff';c.lineWidth=.4*u;c.beginPath();c.moveTo(X-s,Y-s);c.lineTo(X+s,Y+s);c.moveTo(X+s,Y-s);c.lineTo(X-s,Y+s);c.stroke();
  for(const[a,b]of[[-51,-14.9],[-51,-1.1],[-57.9,-8],[-44.1,-8],[57.3,-6.3],[48.1,-6.3],[52.7,-10.9],[-53.4,-21.9],[53.4,-21.9]]){c.fillStyle='#fff';circ(cx+a*u,cy+b*u,.72*u);c.fill();c.fillStyle=FO;circ(cx+a*u,cy+b*u,.5*u);c.fill()}
 }
 [-1,1].forEach((s,n)=>{const X=cx+s*46.3*u,Y=cy+9.8*u,h=H[n*2],v=H[n*2+1],w=Math.hypot(h,v),a=Math.atan2(v,h);
  if(w){halo(X,Y,5.9*u,AZ);c.strokeStyle=AZ;c.lineWidth=.75*u;c.beginPath();c.arc(X,Y,5.9*u,a-.785,a+.785);c.stroke()}
  c.save();c.translate(X+h*2.7*u,Y+v*2.7*u);c.rotate(a);c.scale(1-.16*w,1);c.rotate(-a);c.drawImage(T,-5*u,-5*u,10*u,10*u);c.restore()});
}
T.onload=()=>document.querySelectorAll('.portal').forEach(desenhar);B.onload=()=>T.src='%TAMPA%';B.src='%BASE%';
""".replace("%TAMPA%", (ARTE / "portal_tampa.png").as_uri()).replace("%BASE%", (ARTE / "portal_base.png").as_uri())


def fotografar(nome: str, corpo: str, largura: int, altura: int, escala: float) -> None:
    with tempfile.TemporaryDirectory() as pasta:
        html, png = Path(pasta) / "x.html", Path(pasta) / "x.png"
        html.write_text(f"<!doctype html><meta charset=utf8><style>{CSS}</style>{corpo}<script>{JS}</script>", encoding="utf-8")
        subprocess.run(
            [
                CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files", "--hide-scrollbars", f"--user-data-dir={pasta}/perfil",
                "--virtual-time-budget=4000", f"--force-device-scale-factor={escala}", f"--window-size={largura},{altura}",
                f"--screenshot={png}", html.as_uri(),
            ],
            check=True, capture_output=True, timeout=90,
        )  # fmt: skip
        saida = AQUI / f"{nome}.jpg"
        with Image.open(png) as foto:
            foto.convert("RGB").save(saida, quality=86, optimize=True, progressive=True)
            print(saida.name, foto.size, saida.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    fotografar("banner", capa(), 1600, 960, 1)
    fotografar("play", jogar(), 1280, 720, 1.25)
    fotografar("controls", controles(), 1280, 720, 1.25)
    fotografar("movie", filme(), 1280, 720, 1.25)
