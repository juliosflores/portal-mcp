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
import webbrowser

import configurar
import instalar
from portal_mcp.portal import RAIZ

FUNDO, CAIXA, AZUL, CLARO, CINZA, VERDE, AMBAR = (
    "#0a0f18",
    "#151d2a",
    "#2f7fe6",
    "#ffffff",
    "#b4bfd0",
    "#35d39a",
    "#ffc36d",
)
fala, olhar_usb = instalar.fala, instalar.olhar_usb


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
        self.com_claude = tk.BooleanVar(raiz, False)
        raiz.title("Portal MCP")
        # Medidas em pontos ("p"), como as letras: em pixels o texto era cortado com a tela em 125% ou 150%.
        raiz.configure(bg=FUNDO, padx="27p", pady="21p")
        raiz.protocol("WM_DELETE_WINDOW", self.fechar)
        raiz.resizable(False, False)
        self.foto = tk.PhotoImage(master=raiz, file=str(RAIZ / "painel/arte/icone-pequeno.png")).subsample(2)
        raiz.iconphoto(True, self.foto)
        topo = tk.Frame(raiz, bg=FUNDO)
        topo.pack(anchor="w")
        tk.Label(topo, image=self.foto, bg=FUNDO).pack(side="left", padx=("0p", "14p"))
        self.titulo = tk.Label(topo, bg=FUNDO, fg=CLARO, font=("Segoe UI Semibold", 20), wraplength="380p", justify="left")
        self.titulo.pack(side="left")
        self.corpo = tk.Frame(raiz, bg=FUNDO, width="480p", height="195p")
        self.corpo.pack(fill="both", expand=True, pady=("15p", "0p"))
        self.corpo.pack_propagate(False)
        self.estado = tk.Label(
            raiz, bg=FUNDO, fg=CINZA, font=("Segoe UI", 11), wraplength="480p", justify="left", height=4, anchor="w"
        )
        self.estado.pack(fill="x", pady=("4p", "8p"))
        self.botoes = tk.Frame(raiz, bg=FUNDO)
        self.botoes.pack(fill="x")
        raiz.after(100, self._ouvir)

    # --- pecas -------------------------------------------------------------------------------------------------

    def tela(self, titulo: str, *textos: str) -> None:
        self.vez += 1  # resposta atrasada de uma tela anterior nao vale mais
        for w in (*self.corpo.winfo_children(), *self.botoes.winfo_children()):
            w.destroy()
        self.titulo["text"] = titulo
        self.avisar("")
        for texto in textos:
            tk.Label(
                self.corpo, text=texto, bg=FUNDO, fg=CLARO, font=("Segoe UI", 12), wraplength="472p", justify="left"
            ).pack(anchor="w", pady="4p")

    def botao(self, texto: str, acao, principal: bool = True) -> tk.Button:
        cor = AZUL if principal else CAIXA
        b = tk.Button(
            self.botoes, text=texto, command=acao, bg=cor, fg=CLARO, activebackground="#4b93f0", activeforeground=CLARO,
            disabledforeground="#8b97aa", relief="flat", bd=0, padx="18p", pady="7p", font=("Segoe UI Semibold", 12), cursor="hand2",
            highlightthickness=2, highlightbackground=FUNDO, highlightcolor=CLARO,
        )  # fmt: skip
        b.pack(side="right", padx=("9p", "0p"))
        if principal:
            b.focus_set()
            b.bind("<Return>", lambda _: b.invoke())
        return b

    def avisar(self, texto: str, cor: str = CINZA) -> None:
        self.estado.config(text=texto, fg=cor)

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
        self.ocupado = True
        self.avisar(ocupado)

        def depois(ok, texto):
            self.ocupado = False
            if ok:
                seguinte()
            else:
                botao["state"] = "normal"
                self.avisar(motivo(texto), AMBAR)

        self.fazer(trabalho, depois)

    # --- telas -------------------------------------------------------------------------------------------------

    def inicio(self) -> None:
        self.tela(
            fala("Instalar o Portal MCP", "Install Portal MCP"),
            fala(
                "Seu Portal já precisa ter Android (Q-HEN). Este programa não desbloqueia nada e não mexe no sistema.",
                "Your Portal must already run Android (Q-HEN). This program unlocks nothing and leaves the system alone.",
            ),
            fala("Ele instala o app no seu Portal.", "It installs the app on your Portal."),
        )
        tk.Checkbutton(
            self.corpo, text=fala("Usar também com o Claude Code neste PC", "Also use it with Claude Code on this PC"),
            variable=self.com_claude, bg=FUNDO, fg=CLARO, selectcolor=CAIXA, activebackground=FUNDO, activeforeground=CLARO,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=("6p", "0p"))  # fmt: skip
        self.avisar(
            fala(
                f"Pasta: {RAIZ}\nCom o Claude, não mude esta pasta de lugar depois.",
                f"Folder: {RAIZ}\nIf you use Claude, do not move this folder later.",
            )
        )
        self.botao(fala("Começar", "Start"), self.adb)

    def adb(self) -> None:
        if instalar.adb_pronto():
            self.tela(fala("Preparando", "Getting ready"))
            b = self.botao(fala("Tentar de novo", "Try again"), lambda: self.passo(b, "", tarefa, self.portal))
            tarefa = lambda: instalar.preparar_adb(True)  # noqa: E731
            self.passo(b, fala("Conferindo o ADB...", "Checking ADB..."), tarefa, self.portal)
            return
        self.tela(
            fala("Falta uma ferramenta do Google", "One Google tool is missing"),
            fala(
                "O ADB é o programa que conversa com o Portal. Vou baixar do site do Google (8 MB) e guardar nesta pasta.",
                "ADB is the program that talks to the Portal. I will get it from Google (8 MB) and keep it in this folder.",
            ),
        )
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
            fala("1.  Ligue a tela do Portal e a Depuração USB.", "1.  Turn on the Portal screen and USB debugging."),
            fala("2.  Ponha o cabo no PC.", "2.  Plug the cable into the PC."),
            fala(
                "3.  Puxe o painel de cima e toque em USB Hub até aparecer USB-C. Os controles param enquanto isso.",
                "3.  Pull down the top panel and tap USB Hub until it says USB-C. The controls stop meanwhile.",
            ),
            fala("4.  Se o Portal perguntar, toque em Permitir.", "4.  If the Portal asks, tap Allow."),
        )
        faltas = instalar.faltas()

        def achou():
            self.app()
            self.avisar(fala("PlayStation Portal encontrado.", "PlayStation Portal found."), VERDE)

        def chegou(situacao, _):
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

        self.avisar(faltas["vazio"])
        self.fazer(olhar_usb, chegou)

    def app(self) -> None:
        self.tela(
            fala("Instalar o app no Portal", "Install the app on the Portal"),
            fala(
                "Vai abrir uma janela do Windows perguntando se pode instalar. Você tem 60 segundos: clique em Sim.",
                "Windows will ask if it may install. You have 60 seconds: click Yes.",
            ),
            fala(
                "Deixe o Portal ligado, com a tela desbloqueada, no cabo e com o USB Hub em USB-C.",
                "Keep the Portal on and unlocked, on the cable, with USB Hub on USB-C.",
            ),
        )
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
            fala("O app já está no Portal. Falta o Claude Code conhecer este programa.", "The app is on the Portal. Now Claude Code needs to know this program."),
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
            fala("O Portal MCP está na lista de apps do Portal.", "Portal MCP is in the Portal's app list."),
            fala(
                "Se você usou o cabo, toque em USB Hub até voltar para DualSense. Aí os controles funcionam de novo.",
                "If you used the cable, tap USB Hub until it says DualSense. Then the controls work again.",
            ),
            *(
                [fala("No Claude, abra uma conversa nova e diga: mostra o estado do meu Portal.", "In Claude, open a new conversation and say: show me the state of my Portal.")]
                if self.com_claude.get()
                else []
            ),
        )  # fmt: skip
        self.botao(fala("Fechar", "Close"), self.raiz.destroy)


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
    Janela(raiz).inicio()
    raiz.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception as erro:  # pythonw nao tem console: sem isto a janela so nao abriria
        ctypes.windll.user32.MessageBoxW(None, f"{type(erro).__name__}: {erro}", "Portal MCP", 0x10)
        sys.exit(1)
