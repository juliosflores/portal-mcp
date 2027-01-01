"""Janela do instalador. So telas: quem trabalha e o instalar.py, com as mesmas travas."""

import contextlib
import ctypes
import io
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
import tkinter.font
import webbrowser

from PIL import Image, ImageDraw, ImageFont, ImageTk

import configurar
import instalar
from portal_mcp.portal import RAIZ

FUNDO, CAIXA, BORDA, AZUL, CLARO, CINZA, VERDE, AMBAR = (
    "#0a0f18",
    "#172131",
    "#2c3a52",
    "#2f7fe6",
    "#ffffff",
    "#b4bfd0",
    "#35d39a",
    "#ffc36d",
)
fala, olhar_usb = instalar.fala, instalar.olhar_usb
LARGO, LARGO_ARTE = 445, 222  # em pontos
PAINEL = RAIZ / "painel"
ICONES = {"usb": "\ue88e", "escudo": "\uea18", "baixar": "\ue896", "certo": "\ue73e", "controle": "\ue7fc", "relogio": "\ue823",
          "conversa": "\ue8bd", "tela": "\ue7f4"}  # fmt: skip


class Desenho:
    """Tudo o que nao e texto: cartoes, botoes e o Portal da esquerda, no tamanho da tela de quem abriu."""

    def __init__(self, raiz: tk.Tk) -> None:
        self.raiz, self.ponto = raiz, raiz.winfo_fpixels("1p")

    def px(self, pontos: float) -> int:
        return round(pontos * self.ponto)

    def foto(self, imagem: Image.Image) -> ImageTk.PhotoImage:
        return ImageTk.PhotoImage(imagem, master=self.raiz)

    def caixa(self, largura: int, altura: int, cor: str, borda: str, raio: float = 9, grosso: float = 0.8) -> Image.Image:
        """Retangulo redondo, desenhado 4 vezes maior e reduzido para a borda ficar lisa."""
        i = Image.new("RGB", (largura * 4, altura * 4), FUNDO)
        ImageDraw.Draw(i).rounded_rectangle(
            (2, 2, largura * 4 - 3, altura * 4 - 3), self.px(raio) * 4, cor, borda, max(4, round(grosso * self.ponto * 4))
        )
        return i.resize((largura, altura), Image.Resampling.LANCZOS)

    def simbolo(self, d: ImageDraw.ImageDraw, x: float, y: float, qual: str, lado: float, cor: str) -> None:
        """Icone do proprio Windows; texto curto (um numero) usa a letra comum. Sem a fonte, fica so o circulo."""
        with contextlib.suppress(OSError):
            arquivo = "segmdl2.ttf" if qual in ICONES else "seguisb.ttf"
            fonte = ImageFont.truetype(f"C:/Windows/Fonts/{arquivo}", round(lado))
            d.text((x, y), ICONES.get(qual, qual), cor, fonte, anchor="mm")

    def bola(self, qual: str, lado: int, cor: str = AZUL, fundo: str = CAIXA, tinta: str = CLARO) -> Image.Image:
        i = Image.new("RGB", (lado * 4, lado * 4), fundo)
        d = ImageDraw.Draw(i)
        d.ellipse((0, 0, lado * 4 - 1, lado * 4 - 1), cor)
        self.simbolo(d, lado * 2, lado * 2, qual, lado * (2 if qual in ICONES else 2.3), tinta)
        return i.resize((lado, lado), Image.Resampling.LANCZOS)

    def arte(self, altura: int, qual: str, cabo: bool) -> Image.Image:
        """O Portal do app sobre a arte do app. A telinha mostra a etapa, e o cabo aparece quando ele e preciso."""
        largura, res = self.px(LARGO_ARTE), PAINEL / "res/drawable-nodpi"
        L, A = largura * 2, altura * 2
        fundo = Image.open(res / "fundo.jpg").convert("RGB")
        k = A / fundo.height
        i = fundo.resize((round(fundo.width * k), A)).crop((round(fundo.width * k * 0.6), 0, round(fundo.width * k * 0.6) + L, A))
        sombra = Image.linear_gradient("L").rotate(90).resize((L, A)).point(lambda n: max(0, (n - 190) * 255 // 65))
        i.paste(Image.new("RGB", (L, A), FUNDO), (0, 0), sombra)  # some devagar na direcao do texto
        d, u, X, Y = ImageDraw.Draw(i), L * 0.93 / 129, L * 0.485, A * 0.45
        if cabo:
            baixo = A + 4 * u
            curva = []
            for n in range(61):  # desce reto e vai fazendo a curva para a esquerda
                k = n / 60
                curva.append((X - 34 * u * k * k * k, Y + 30 * u + (baixo - Y - 30 * u) * k))
            for grosso, cor, sai in ((3.4, "#05080f", 0), (2.6, "#26324a", 0), (0.7, "#7f95bb", -0.6)):
                d.line([(x + sai * u, y) for x, y in curva], cor, round(grosso * u), joint="curve")
            d.rounded_rectangle((X - 2.2 * u, Y + 28 * u, X + 2.2 * u, Y + 35 * u), u, "#1a2335")
            d.rounded_rectangle((X - 3.2 * u, Y + 18 * u, X + 3.2 * u, Y + 30 * u), 1.2 * u, "#dbe4f2", "#8fa3c2", round(0.4 * u))
        portal = Image.open(res / "portal_base.png").convert("RGBA").resize((round(129 * u), round(64 * u)), Image.Resampling.LANCZOS)
        i.paste(portal, (round(X - 64.5 * u), round(Y - 30.5 * u)), portal)
        if qual == "app":
            lado = round(22 * u)
            icone = Image.open(PAINEL / "arte/icone-pequeno.png").convert("RGBA").resize((lado, lado), Image.Resampling.LANCZOS)
            i.paste(icone, (round(X - lado / 2), round(Y - 1.5 * u - lado / 2)), icone)
        else:
            self.simbolo(d, X, Y - 1.5 * u, qual, 20 * u, VERDE if qual == "certo" else "#8fc7ff")
        with contextlib.suppress(OSError):
            fonte = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", self.px(20) * 2)
            d.text((X, A * 0.16), "Portal MCP", CLARO, fonte, anchor="mm")
        return i.resize((largura, altura), Image.Resampling.LANCZOS)


class _SemJanelaPreta(subprocess.Popen):
    """A janela roda sem console. Sem isto, cada consulta ao ADB abriria uma janela preta, a cada 2 segundos."""

    def __init__(self, *args, creationflags: int = 0, **kwargs) -> None:
        super().__init__(*args, creationflags=creationflags | subprocess.CREATE_NO_WINDOW, **kwargs)


def motivo(texto: str) -> str:
    """A ultima linha com problema, sem a etiqueta nem a instrucao que derrubaria o ADB de outro programa."""
    linhas = [m[1] for m in re.finditer(r"^\[(?:falta|missing)\] (.+)$", texto, re.M)]
    return linhas[-1] if linhas else fala("Não deu certo. Tente de novo.", "It did not work. Try again.")


def _caixa_do_windows(texto: str, sim: bool) -> bool:
    return sim or ctypes.windll.user32.MessageBoxW(None, texto, "Portal MCP", 0x04 | 0x20 | 0x100 | 0x40000) == 6


class Janela:
    def __init__(self, raiz: tk.Tk) -> None:
        self.raiz, self.fila, self.vez, self.ocupado = raiz, queue.SimpleQueue(), 0, False
        self.procurando, self.cor_luz = False, AZUL
        self.com_claude = tk.BooleanVar(raiz, False)
        raiz.title("Portal MCP")
        # Medidas em pontos ("p"), como as letras: em pixels o texto era cortado com a tela em 125% ou 150%.
        raiz.configure(bg=FUNDO)
        raiz.protocol("WM_DELETE_WINDOW", self.fechar)
        raiz.resizable(False, False)
        self.desenho = Desenho(raiz)
        self.foto = tk.PhotoImage(master=raiz, file=str(PAINEL / "arte/icone-pequeno.png"))
        raiz.iconphoto(True, self.foto)
        self.arte = tk.Label(raiz, bg=FUNDO, bd=0)
        self.arte.pack(side="left", fill="y")
        lado = tk.Frame(raiz, bg=FUNDO, padx="22p", pady="18p")
        lado.pack(side="left", fill="both", expand=True)
        self.etapas = tk.Canvas(lado, bg=FUNDO, width=f"{LARGO}p", height="22p", highlightthickness=0)
        self.etapas.pack(anchor="w")
        self.titulo = tk.Label(lado, bg=FUNDO, fg=CLARO, font=("Segoe UI Semibold", 22), wraplength=f"{LARGO}p", justify="left")
        self.titulo.pack(anchor="w", pady=("12p", "0p"))
        self.corpo = tk.Frame(lado, bg=FUNDO, width=f"{LARGO}p", height="212p")
        self.corpo.pack(fill="both", expand=True, pady=("8p", "0p"))
        self.corpo.pack_propagate(False)
        linha = tk.Frame(lado, bg=FUNDO)
        linha.pack(fill="x", pady=("4p", "6p"))
        self.luz = tk.Canvas(linha, bg=FUNDO, width="10p", height="16p", highlightthickness=0)
        self.luz.pack(side="left", anchor="n")
        self.estado = tk.Label(
            linha, bg=FUNDO, fg=CINZA, font=("Segoe UI", 11), wraplength=f"{LARGO - 12}p", justify="left", height=4, anchor="nw"
        )
        self.estado.pack(side="left", fill="x")
        faixa = tk.Frame(lado, bg=FUNDO, height="36p")  # altura fixa: a janela nao pula nas telas sem botao
        faixa.pack(fill="x")
        faixa.pack_propagate(False)
        self.botoes = tk.Frame(faixa, bg=FUNDO)
        self.botoes.pack(side="right")
        raiz.after(400, self._piscar)
        raiz.after(100, self._ouvir)

    # --- pecas -------------------------------------------------------------------------------------------------

    def tela(self, titulo: str, *cartoes: tuple[str, str], etapa: int = 0, arte: str = "app", cabo: bool = False) -> None:
        """`cartoes` sao (icone ou numero, frase)."""
        self.vez += 1  # resposta atrasada de uma tela anterior nao vale mais
        for w in (*self.corpo.winfo_children(), *self.botoes.winfo_children()):
            w.destroy()
        self.titulo["text"] = titulo
        self.procurando = False
        self.avisar("")
        for icone, texto in cartoes:
            self.cartao(icone, texto)
        self._etapas(etapa)
        self.raiz.update_idletasks()
        self.arte.foto = self.desenho.foto(self.desenho.arte(self.arte.master.winfo_reqheight(), arte, cabo))
        self.arte["image"] = self.arte.foto

    def cartao(self, icone: str, texto: str) -> None:
        px, largura = self.desenho.px, self.desenho.px(LARGO)
        c = tk.Canvas(self.corpo, bg=FUNDO, width=largura, highlightthickness=0)
        frase = c.create_text(px(48), 0, text=texto, fill=CLARO, font=("Segoe UI", 12), width=px(LARGO - 60), anchor="nw")
        _, cima, _, baixo = c.bbox(frase)
        altura = max(baixo - cima + px(14), px(38))
        c.fotos = (
            self.desenho.foto(self.desenho.caixa(largura, altura, CAIXA, BORDA)),
            self.desenho.foto(self.desenho.bola(icone, px(25))),
        )
        c.tag_lower(c.create_image(0, 0, image=c.fotos[0], anchor="nw"))
        c.create_image(px(25), altura // 2, image=c.fotos[1])
        c.coords(frase, px(48), (altura - baixo + cima) // 2 - cima)
        c["height"] = altura
        c.pack(anchor="w", pady="3p")

    def _etapas(self, atual: int) -> None:
        px, c = self.desenho.px, self.etapas
        c.delete("all")
        nomes = fala("Preparar,Conectar,Instalar,Pronto", "Prepare,Connect,Install,Done").split(",")
        c.fotos, x = [], 0
        for n, nome in enumerate(nomes):
            feito = n < atual or atual == len(nomes) - 1
            cor = VERDE if feito else AZUL if n == atual else CAIXA
            tinta = FUNDO if feito else CLARO if n == atual else CINZA
            c.fotos.append(self.desenho.foto(self.desenho.bola("certo" if feito else str(n + 1), px(18), cor, FUNDO, tinta)))
            c.create_image(x, px(2), image=c.fotos[-1], anchor="nw")
            t = c.create_text(
                x + px(24), px(11), text=nome, anchor="w", fill=CLARO if feito or n == atual else CINZA, font=("Segoe UI", 11)
            )
            x = c.bbox(t)[2] + px(8)
            if n < len(nomes) - 1:
                c.create_line(x, px(11), x + px(20), px(11), fill=VERDE if n < atual else "#34415a", width=px(1.2))
                x += px(28)

    def botao(self, texto: str, acao, principal: bool = True) -> tk.Button:
        cor, clara, borda = (AZUL, "#4b93f0", "#6fb0ff") if principal else (CAIXA, "#22304a", BORDA)
        letra = ("Segoe UI Semibold", 12)
        px = self.desenho.px
        largura, altura = tkinter.font.Font(root=self.raiz, font=letra).measure(texto) + px(40), px(35)
        normal, perto, foco, parado = (
            self.desenho.foto(self.desenho.caixa(largura, altura, *cores, *([17] if len(cores) == 2 else [])))
            for cores in ((cor, borda), (clara, borda), (cor, CLARO, 17, 1.6), ("#1d2738", "#1d2738"))
        )
        b = tk.Button(
            self.botoes, text=texto, command=acao, image=normal, compound="center", bg=FUNDO, fg=CLARO, activebackground=FUNDO,
            activeforeground=CLARO, disabledforeground="#8b97aa", relief="flat", overrelief="flat", bd=0, padx=0, pady=0, font=letra,
            cursor="hand2", highlightthickness=0,
        )  # fmt: skip

        def pintar(mouse: bool = False) -> None:
            b["image"] = parado if b["state"] == "disabled" else perto if mouse else foco if b.focus_get() is b else normal

        b.fotos, b.pintar = (normal, perto, foco, parado), pintar
        b.bind("<Enter>", lambda _: pintar(True))
        for evento in ("<Leave>", "<FocusIn>", "<FocusOut>"):
            b.bind(evento, lambda _: pintar())
        b.bind("<Return>", lambda _: b.invoke() or "break")  # quem andou com Tab quer este, nao o principal
        b.pack(side="right", padx=("9p", "0p"))
        if principal:
            self.raiz.bind("<Return>", lambda _: b.winfo_exists() and b.invoke())
        return b

    def avisar(self, texto: str, cor: str = CINZA) -> None:
        self.estado.config(text=texto, fg=cor)
        self.cor_luz = AZUL if cor == CINZA else cor
        self._luz(bool(texto) and (cor != CINZA or self.ocupado or self.procurando))

    def _luz(self, acesa: bool) -> None:
        px = self.desenho.px
        self.luz.delete("all")
        if acesa:
            self.luz.create_oval(px(1), px(6), px(7), px(12), fill=self.cor_luz, outline="")

    def _piscar(self) -> None:
        """A bolinha pisca enquanto ha trabalho: a janela nao parece travada."""
        self.raiz.after(400, self._piscar)
        if self.ocupado or self.procurando:
            self._luz(not self.luz.find_all())

    def fazer(self, trabalho, depois) -> None:
        """Roda fora da tela para ela nao travar e entrega (resultado, texto) a `depois`."""
        vez = self.vez

        def roda():
            escrito = io.StringIO()
            try:
                with contextlib.redirect_stdout(escrito):
                    resultado = trabalho()
            except Exception as erro:  # a janela nao tem console: o erro precisa aparecer nela
                resultado = None
                escrito.write(f"\n[falta] {instalar.explicar(erro)}\n")
            self.fila.put((vez, depois, resultado, escrito.getvalue()))

        threading.Thread(target=roda, daemon=True).start()

    def _ouvir(self) -> None:
        self.raiz.after(100, self._ouvir)  # antes do trabalho: um erro nele nao pode deixar a janela surda
        with contextlib.suppress(queue.Empty):
            while True:
                vez, depois, resultado, texto = self.fila.get_nowait()
                if vez == self.vez:
                    depois(resultado, texto)

    def fechar(self) -> None:
        """Fechar no meio da instalacao deixaria a pergunta do Windows aberta, sem esta janela para contar o resultado."""
        if not self.ocupado or _caixa_do_windows(
            fala("Ainda estou trabalhando. Fechar mesmo assim?", "Still working. Close anyway?"), False
        ):
            self.raiz.destroy()

    def passo(self, botao: tk.Button, ocupado: str, trabalho, seguinte) -> None:
        """Um botao que trabalha: avanca se deu certo, ou diz o motivo e deixa tentar de novo."""
        botao["state"] = "disabled"
        botao.pintar()
        self.ocupado = True
        self.avisar(ocupado)

        def depois(ok, texto):
            self.ocupado = False
            if ok:
                seguinte()
            else:
                botao["state"] = "normal"
                botao.pintar()
                self.avisar(motivo(texto), AMBAR)

        self.fazer(trabalho, depois)

    # --- telas -------------------------------------------------------------------------------------------------

    def inicio(self) -> None:
        self.tela(
            fala("Instalar o Portal MCP", "Install Portal MCP"),
            ("controle", fala(
                "Seu Portal já precisa ter Android (Q-HEN). Este programa não desbloqueia nada e não mexe no sistema.",
                "Your Portal must already run Android (Q-HEN). This program unlocks nothing and leaves the system alone.",
            )),
            ("baixar", fala("Ele instala o app no seu Portal.", "It installs the app on your Portal.")),
        )
        lado = self.desenho.px(16)
        vazia = self.desenho.foto(self.desenho.caixa(lado, lado, CAIXA, CINZA, 3, 1))
        cheia = self.desenho.caixa(lado * 4, lado * 4, AZUL, AZUL, 12)
        self.desenho.simbolo(ImageDraw.Draw(cheia), lado * 2, lado * 2, "certo", lado * 2.6, CLARO)
        marcada = self.desenho.foto(cheia.resize((lado, lado), Image.Resampling.LANCZOS))
        marca = tk.Checkbutton(
            self.corpo, text=fala("  Usar também com o Claude Code neste PC", "  Also use it with Claude Code on this PC"),
            variable=self.com_claude, bg=FUNDO, fg=CLARO, selectcolor=FUNDO, activebackground=FUNDO, activeforeground=CLARO,
            font=("Segoe UI", 12), indicatoron=False, image=vazia, selectimage=marcada, compound="left", bd=0, relief="flat",
            offrelief="flat", overrelief="flat", cursor="hand2", highlightthickness=1, highlightbackground=FUNDO, highlightcolor=AZUL,
        )  # fmt: skip
        marca.fotos = (vazia, marcada)
        marca.pack(anchor="w", pady=("8p", "0p"))
        self.avisar(
            fala(
                f"Pasta: {RAIZ}\nCom o Claude, não mude esta pasta de lugar depois.",
                f"Folder: {RAIZ}\nIf you use Claude, do not move this folder later.",
            )
        )
        self.botao(fala("Começar", "Start"), self.adb)

    def adb(self) -> None:
        if instalar.adb_pronto():
            self.tela(fala("Preparando", "Getting ready"), arte="baixar")
            b = self.botao(fala("Tentar de novo", "Try again"), lambda: self.passo(b, "", tarefa, self.portal))
            tarefa = lambda: instalar.preparar_adb(True)  # noqa: E731
            self.passo(b, fala("Conferindo o ADB...", "Checking ADB..."), tarefa, self.portal)
            return
        self.tela(
            fala("Falta uma ferramenta do Google", "One Google tool is missing"),
            ("baixar", fala(
                "O ADB é o programa que conversa com o Portal. Vou baixar do site do Google (8\u00a0MB) e guardar nesta pasta.",
                "ADB is the program that talks to the Portal. I will get it from Google (8\u00a0MB) and keep it in this folder.",
            )),
            arte="baixar",
        )  # fmt: skip
        b = self.botao(
            fala("Aceito os termos, baixar", "I accept the terms, download"),
            lambda: self.passo(
                b, fala("Baixando...", "Downloading..."), lambda: instalar.preparar_adb(True), self.portal
            ),
        )
        self.botao(fala("Ler os termos", "Read the terms"), lambda: webbrowser.open(instalar.ADB_TERMOS), False)

    def portal(self) -> None:
        if instalar.cadastrado():
            self.app()
            return
        self.tela(
            fala("Ligue o Portal no PC", "Connect the Portal to the PC"),
            ("1", fala("Ligue a tela do Portal e a Depuração USB.", "Turn on the Portal screen and USB debugging.")),
            ("2", fala("Ponha o cabo no PC.", "Plug the cable into the PC.")),
            ("3", fala(
                "Puxe o painel de cima e toque em USB Hub até aparecer USB-C. Os controles param enquanto isso.",
                "Pull down the top panel and tap USB Hub until it says USB-C. The controls stop meanwhile.",
            )),
            ("4", fala("Se o Portal perguntar, toque em Permitir.", "If the Portal asks, tap Allow.")),
            etapa=1, arte="usb", cabo=True,
        )  # fmt: skip
        faltas = instalar.faltas()

        def achou():
            self.app()
            self.avisar(fala("PlayStation Portal encontrado.", "PlayStation Portal found."), VERDE)

        def chegou(situacao, _):
            self.procurando = situacao != "pronto"
            if situacao == "pronto":  # so ha um Portal no cabo: segue sozinho, sem mais um clique
                b = self.botao(fala("Tentar de novo", "Try again"), lambda: usar(b))
                usar(b)
                return
            self.avisar(faltas.get(situacao, faltas["adb"]), CINZA if situacao == "vazio" else AMBAR)
            vez = self.vez
            self.raiz.after(2000, lambda: vez == self.vez and self.fazer(olhar_usb, chegou))

        def usar(b):
            self.passo(
                b,
                fala("Achei. Conferindo...", "Found it. Checking..."),
                lambda: configurar.vincular(RAIZ / "serie.txt") or True,
                achou,
            )

        self.procurando = True
        self.avisar(faltas["vazio"])
        self.fazer(olhar_usb, chegou)

    def app(self) -> None:
        self.tela(
            fala("Instalar o app no Portal", "Install the app on the Portal"),
            ("relogio", fala(
                "Vai abrir uma janela do Windows perguntando se pode instalar. Você tem 60 segundos: clique em Sim.",
                "Windows will ask if it may install. You have 60 seconds: click Yes.",
            )),
            ("usb", fala(
                "Deixe o Portal ligado, com a tela desbloqueada, no cabo e com o USB Hub em USB-C.",
                "Keep the Portal on and unlocked, on the cable, with USB Hub on USB-C.",
            )),
            etapa=2, arte="app", cabo=True,
        )  # fmt: skip
        b = self.botao(
            fala("Instalar o app", "Install the app"),
            lambda: self.passo(
                b,
                fala("Baixando e instalando. Responda a janela do Windows.", "Downloading and installing. Answer the Windows dialog."),
                lambda: instalar.instalar_app(True),
                self.claude if self.com_claude.get() else self.fim,
            ),
        )  # fmt: skip

    def claude(self) -> None:
        self.tela(
            fala("Ligar ao Claude", "Connect to Claude"),
            ("conversa", fala("O app já está no Portal. Falta o Claude Code conhecer este programa.", "The app is on the Portal. Now Claude Code needs to know this program.")),
            etapa=2, arte="conversa",
        )  # fmt: skip
        b = self.botao(
            fala("Ligar ao Claude", "Connect to Claude"),
            lambda: self.passo(
                b, fala("Registrando...", "Registering..."), lambda: instalar.registrar(False), self.fim
            ),
        )
        self.botao(fala("Pular", "Skip"), self.fim_sem_claude, False)
        self.botao(
            fala("Baixar o Claude Code", "Get Claude Code"),
            lambda: webbrowser.open("https://claude.com/claude-code"),
            False,
        )

    def fim_sem_claude(self) -> None:
        self.com_claude.set(False)
        self.fim()

    def fim(self) -> None:
        self.tela(
            fala("Pronto", "Done"),
            ("certo", fala("O Portal MCP está na lista de apps do Portal.", "Portal MCP is in the Portal's app list.")),
            ("controle", fala(
                "Se você usou o cabo, toque em USB Hub até voltar para DualSense. Aí os controles funcionam de novo.",
                "If you used the cable, tap USB Hub until it says DualSense. Then the controls work again.",
            )),
            *(
                [("conversa", fala("No Claude, abra uma conversa nova e diga: mostra o estado do meu Portal.", "In Claude, open a new conversation and say: show me the state of my Portal."))]
                if self.com_claude.get()
                else []
            ),
            etapa=3, arte="certo",
        )  # fmt: skip
        self.botao(fala("Fechar", "Close"), self.raiz.destroy)


def barra_escura(raiz: tk.Tk) -> None:
    """A barra do titulo no tom da janela. Windows que nao conhece o pedido ignora."""
    with contextlib.suppress(OSError, AttributeError):
        raiz.update_idletasks()
        janela = ctypes.windll.user32.GetAncestor(raiz.winfo_id(), 2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(janela), 20, ctypes.byref(ctypes.c_int(1)), 4)


def ja_aberta() -> bool:
    """Dois cliques de novo trazem a janela que ja existe, em vez de instalar em dobro. O Windows solta a marca no fim."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW(None, False, "Local\\PortalMCP-instalador")
    if ctypes.get_last_error() != 183:  # ERROR_ALREADY_EXISTS
        return False
    ctypes.windll.user32.SetForegroundWindow(ctypes.windll.user32.FindWindowW("TkTopLevel", "Portal MCP"))
    return True


def main() -> None:
    if ja_aberta():
        return
    subprocess.Popen = _SemJanelaPreta
    instalar.perguntar = _caixa_do_windows
    with contextlib.suppress(OSError, AttributeError):
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    raiz = tk.Tk()
    raiz.withdraw()  # so aparece pronta
    Janela(raiz).inicio()
    barra_escura(raiz)
    raiz.deiconify()
    raiz.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception as erro:  # pythonw nao tem console: sem isto a janela so nao abriria
        ctypes.windll.user32.MessageBoxW(None, f"{type(erro).__name__}: {erro}", "Portal MCP", 0x10)
        sys.exit(1)
