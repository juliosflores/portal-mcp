"""O Portal de verdade: acha so o Portal do dono, passa tudo pela trava e sabe usar o Q-HEN."""

import contextlib
import difflib
import glob
import hashlib
import os
import re
import shlex
import threading
import time
import zipfile
from pathlib import Path

from android_pilot.device import AdbDevice, DeviceError, _resolve_adb, _run

from . import confirmar, guarda, leitura

RAIZ = Path(__file__).resolve().parent.parent
RECEBIDOS = RAIZ / "recebidos"
TAILSCALE = RAIZ / "tailscale.txt"  # ultimo endereco do Portal; fora do git


def _ler_serie() -> str:
    """O numero de serie do Portal: variavel PORTAL_SERIE ou o arquivo serie.txt (fora do git)."""
    arquivo = RAIZ / "serie.txt"
    return os.environ.get("PORTAL_SERIE") or (arquivo.read_text().strip() if arquivo.is_file() else "")


SERIE = _ler_serie()
TILE_USB = "com.qhen/.UsbModeTileService"
TILE_DESEMPENHO = "com.qhen/.PerfModeTileService"
PROP_USB = "sys.qhen.usb_device_mode"
PROP_DESEMPENHO = "sys.qhen.perf_mode"
LAUNCHER = "com.kyozx.portalhome"
NOMES = {
    "NotificationShade": "tela bloqueada ou painel de avisos aberto",
    guarda.PAINEL: "Portal MCP",
    "com.android.chrome": "Chrome",
    "com.android.settings": "Configuracoes",
    "com.android.vending": "Play Store",
    "com.playstation.qlite.qmaster": "PS Remote Play (Qmaster)",
    "com.crunchyroll.crunchyroid": "Crunchyroll",
    "com.google.android.youtube": "YouTube",
    "com.google.android.documentsui": "Arquivos",
    "com.amazon.avod.thirdpartyclient": "Prime Video",
    LAUNCHER: "Portal Launcher (tela inicial)",
    "com.limelight": "Moonlight",
    "com.metallic.chiaki": "Chiaki",
    "org.portalmcp.chiaki": "Chiaki Portal",
    "com.netflix.mediaclient": "Netflix",
    "com.tailscale.ipn": "Tailscale",
    "com.valvesoftware.steamlink": "Steam Link",
    "org.ppsspp.ppsspp": "PPSSPP",
}
SEM_PORTAL = (
    "O Portal nao apareceu. Peca ao dono: ligar a tela, por o cabo no PC e tocar no botao 'USB Hub' ate a letrinha "
    "de baixo virar 'USB-C'. Sem cabo: ligar a 'Depuracao por Wi-Fi' no Portal, na mesma rede do PC."
)
_LENTOS = {"install": 600, "uninstall": 120, "push": 3600, "pull": 3600, "connect": 20}


def _prazo(args: tuple[str, ...]) -> float:
    """Gravar a tela leva o tempo do video mais o envio, que pelo Tailscale pode ser lento."""
    if args[0] == "shell" and args[1].startswith("ping -c 150 "):
        return 60
    if args[0] == "shell" and args[1].startswith("du "):
        return 60
    gravando = next((s for s, c in guarda.GRAVAR.items() if args == ("exec-out", c)), 0)
    return gravando + 90 if gravando else _LENTOS.get(args[0], 15)


def achar_adb() -> str | None:
    """ADB_PATH, o do winget, o baixado pelo instalador. None deixa a base procurar no PATH."""
    if caminho := os.environ.get("ADB_PATH"):
        return caminho
    base = os.environ.get("LOCALAPPDATA", "")
    if do_winget := glob.glob(base + r"\Microsoft\WinGet\Packages\Google.PlatformTools*\platform-tools\adb.exe"):
        return do_winget[0]
    baixado = RAIZ / "ferramentas" / "platform-tools" / "adb.exe"
    return str(baixado) if baixado.is_file() else None


class Portal(AdbDevice):
    """Um AdbDevice que so aceita o Portal do dono e so roda o que a trava deixa."""

    def __init__(self, adb: str | None = None, serie: str | None = None) -> None:
        super().__init__(adb, None)
        self.serie = serie or SERIE
        self._trava_conexao = threading.RLock()
        self._painel = None
        self._rapido = None
        self._lendo_tela = False
        self._gesto: tuple[str, str, str] | None = None
        self._esperado: str | None = None
        self._janela_digitacao: str | None = None
        self._digitando = False
        self._jogos: set[str] = set()

    # --- conexao -----------------------------------------------------------------------------------------------

    def _rodar(self, *args: str, timeout: float = 15) -> bytes:
        """O erro do adb repete o comando, com serie ou IP dentro. Ele vai para a conversa: sai sem os dois."""
        try:
            return _run(*args, timeout=timeout)
        except DeviceError as erro:
            texto = str(erro)
            for segredo in filter(None, (self.serie, self.serial)):
                texto = texto.replace(segredo, "<oculto>")
            raise DeviceError(re.sub(r"\d+(?:\.\d+){3}(?::\d+)?", "<oculto>", texto)) from None

    def _adb_geral(self, *args: str) -> str:
        if args[:1] not in (("devices",), ("mdns",), ("connect",)):
            raise guarda.Bloqueado("Apenas descoberta e conexão podem usar o ADB sem aparelho selecionado.")
        guarda.conferir(args)
        if self.adb_path is None:
            self.adb_path = _resolve_adb(self._pinned_adb)
        return self._rodar(self.adb_path, *args, timeout=_LENTOS.get(args[0], 15)).decode(errors="replace")

    def _candidatos(self) -> list[str]:
        """Aparelhos prontos que se dizem Portal, cabo primeiro. Celular ligado no mesmo PC fica de fora."""
        if not self.serie:
            raise DeviceError("falta o serie.txt com o numero de serie do Portal (1a coluna de 'adb devices')")
        prontos = []
        for linha in self._adb_geral("devices", "-l").splitlines()[1:]:
            partes = linha.split()
            if len(partes) > 1 and partes[1] == "device" and "model:PlayStation_Portal" in partes:
                prontos.append(partes[0])
        return sorted(prontos, key=lambda s: s != self.serie)

    def _e_o_portal(self, endereco: str) -> bool:
        guarda.conferir(("shell", "getprop ro.serialno"))
        try:
            return self._rodar(self.adb_path, "-s", endereco, "shell", "getprop ro.serialno").decode().strip() == self.serie
        except DeviceError:
            return False

    def enderecos_wifi(self) -> list[str]:
        """Onde o Portal anuncia a depuracao sem fio agora (a porta muda a cada vez).

        Ao trocar de rede o Android anuncia de novo com " (2)" no nome, e o anuncio velho ainda fica na lista.
        """
        padrao = rf"^adb-{re.escape(self.serie)}\S*(?: \(\d+\))?\s+_adb-tls-connect\._tcp\.?\s+(\d+\.\d+\.\d+\.\d+:\d+)\s*$"
        return re.findall(padrao, self._adb_geral("mdns", "services"), re.M)

    def conectar_wifi(self) -> str:
        """Conecta sem cabo; devolve o endereco."""
        with self._trava_conexao:
            for endereco in self.enderecos_wifi():
                self._adb_geral("connect", endereco)  # o adb responde 0 ate quando falha: quem decide e a conferencia
                if self._e_o_portal(endereco):
                    return endereco
        raise DeviceError("nao achei o Portal no Wi-Fi: a 'Depuracao por Wi-Fi' esta ligada nele e na mesma rede do PC?")

    def ip_tailscale(self) -> str | None:
        """O IP do Portal no Tailscale agora; None se a VPN esta desligada."""
        ips = re.findall(r"^\s+inet (\d+\.\d+\.\d+\.\d+)[/ ]", self.shell(guarda.REDE_TAILSCALE), re.M)
        return next((ip for ip in ips if guarda.do_tailscale(ip)), None)

    def guardar_tailscale(self) -> str | None:
        """Anota IP e porta da depuracao, para achar o Portal quando o PC nao estiver na mesma rede."""
        ip = self.ip_tailscale()
        atual = self.connect()[1]
        if ":" not in atual:  # no cabo nao ha porta no endereco atual
            atual = next(iter(self.enderecos_wifi()), "")
        porta = atual.rpartition(":")[2]
        if not ip or not porta.isdigit() or not 1024 <= int(porta) <= 65535:
            return None
        TAILSCALE.write_text(f"{ip}:{porta}\n", encoding="utf-8")
        return ip

    def mudar_tailscale(self, ligado: bool) -> bool:
        """Comando do proprio Tailscale. Com o app parado ele nao responde: ai abre o app e volta para onde estava."""

        def certo() -> bool:
            return bool(self.ip_tailscale()) == ligado

        if certo():
            return True
        self.shell(guarda.TAILSCALE[ligado])
        if self._esperar(certo, 8):
            return True
        menu, antes = self.menu(), self.na_frente()
        if not ligado or "com.tailscale.ipn" not in menu:
            return False
        self.abrir("com.tailscale.ipn")
        try:
            if self._esperar(certo, 6):
                return True
            self.shell(guarda.TAILSCALE[ligado])
            return self._esperar(certo, 10)
        finally:
            if antes in menu and antes != "com.tailscale.ipn":
                self.abrir(antes)

    def conectar_tailscale(self, porta: int | None = None) -> str:
        with self._trava_conexao:
            endereco = TAILSCALE.read_text(encoding="utf-8").strip() if TAILSCALE.is_file() else ""
            if not endereco:
                raise DeviceError("ainda nao sei o endereco: ligue o Tailscale do Portal uma vez com o PC na mesma rede")
            if porta is not None:
                endereco = f"{endereco.rpartition(':')[0]}:{porta}"
            self._adb_geral("connect", endereco)
            if self._e_o_portal(endereco):
                return endereco
        raise DeviceError(
            "o Portal nao respondeu pelo Tailscale. Confira o Tailscale nos dois e a 'Depuracao por Wi-Fi' no Portal; a porta "
            "muda quando ela religa: leia o numero na tela dele e passe em 'porta'"
        )

    def connect(self) -> tuple[str, str]:
        with self._trava_conexao:
            if self.serial is None:
                achado = next((s for s in self._candidatos() if self._e_o_portal(s)), None)
                if achado is None:
                    try:
                        achado = self.conectar_wifi()
                    except DeviceError as erro:
                        try:
                            achado = self.conectar_tailscale()
                        except (DeviceError, ValueError):
                            raise DeviceError(SEM_PORTAL) from erro
                self.serial = achado
                if self._painel is False:
                    self._painel = None
            return self.adb_path, self.serial

    def usar(self, via: str, porta: int | None = None) -> str:
        """Troca a conexao: 'cabo', 'wifi', 'tailscale' ou 'auto'."""
        with self._trava_conexao:
            if via == "wifi":
                self._adb_geral("devices", "-l")  # acha o adb e acorda o servidor
                outros = (s for s in self._candidatos() if s != self.serie and not guarda.do_tailscale(s.partition(":")[0]))
                novo = next((s for s in outros if self._e_o_portal(s)), None)
                self.serial = novo or self.conectar_wifi()
            elif via == "tailscale":
                self._adb_geral("devices", "-l")
                self.serial = self.conectar_tailscale(porta)
            elif via == "cabo":
                if self.serie not in self._candidatos() or not self._e_o_portal(self.serie):
                    raise DeviceError(SEM_PORTAL)
                self.serial = self.serie
            else:
                self.serial = None
                self.connect()
            if self._painel is False:
                self._painel = None
            return self.conexao()

    def conexao(self) -> str:
        atual = self.connect()[1]
        if atual == self.serie:
            return "cabo"
        return "Tailscale" if guarda.do_tailscale(atual.partition(":")[0]) else "Wi-Fi"

    @contextlib.contextmanager
    def alvo(self, app: str | None, digitando: bool = False):
        """Mantém o destino por uma só ação, inclusive tap, limpeza e Enter de type."""
        with self._trava_conexao:
            self._esperado = guarda.pacote(app) if app is not None else None
            self._digitando = digitando
            try:
                yield
            finally:
                self._esperado = None
                self._digitando = False
                self._janela_digitacao = None

    def _conferir_destino(self, janela: str, pacote: str) -> None:
        if self._esperado is not None and pacote != self._esperado:
            raise guarda.Bloqueado("O app esperado não está em primeiro plano. Confira a tela.")
        if self._digitando:
            if self._janela_digitacao is not None and janela != self._janela_digitacao:
                raise guarda.Bloqueado("A janela mudou durante a digitação. Confira o campo antes de continuar.")
            self._janela_digitacao = janela

    @contextlib.contextmanager
    def preparar_gesto(self):
        """Uma árvore nova para localizar o elemento e verificar o mesmo gesto, sob a trava."""
        with self._trava_conexao:
            if self._gesto is not None:
                raise guarda.Bloqueado("Outro gesto em preparação.")
            janela, pacote = guarda.foco(self.shell("dumpsys window"))
            self._conferir_destino(janela, pacote)
            xml = self.ui_dump()
            self._gesto = janela, pacote, xml
            try:
                yield xml
            finally:
                self._gesto = None

    def _adb(self, *args: str) -> bytes:
        """O unico caminho ate o Portal. Nunca repete sozinho: uma acao poderia sair duas vezes."""
        guarda.conferir(args)
        # A mesma trava cobre a leitura, a entrada e a troca de conexao. As leituras
        # passam novamente por _adb (RLock), sem disparar outra verificacao de tela.
        with self._trava_conexao:
            adb, serial = self.connect()
            interno = args[0] == "shell" and (args[1] in guarda.CANAL.values() or args[1] in guarda.RAPIDO.values())
            if not self._lendo_tela and not interno:
                self._consultar_painel(args)
            args = self._autorizar(args)
            colar = args[0] == "shell" and args[1].startswith(guarda.COPIAR)
            if colar and not self._painel:
                raise guarda.Bloqueado("Instale o painel 0.2.0 ou superior para escrever com acentos.")
            saida_direcionada = self._esperado is not None and args[0] == "shell" and args[1].startswith("input ")
            if guarda.exige_tela(args) or colar or saida_direcionada:
                # O RLock impede que outra chamada use esta exceção durante a leitura.
                self._lendo_tela = True
                try:
                    if self._gesto is not None and args[1].startswith(("input tap ", "input swipe ")):
                        antes, pacote, xml = self._gesto
                        self._gesto = None
                    else:
                        antes, pacote = guarda.foco(self.shell("dumpsys window"))
                        self._conferir_destino(antes, pacote)
                        direto = self._jogo_direto(args, pacote)
                        if guarda.eh_sequencia(args) and not direto:
                            # A tela e conferida uma vez so: fora de um jogo, o 2o botao ja cairia em outra tela.
                            raise guarda.Bloqueado("Sequencia so em app baixado e com app_esperado. Aqui use controle, um por vez.")
                        xml = None if direto else self.shell(guarda.LER_TELA)
                    campo = colar or args[1].startswith(("input text ", "input keyevent KEYCODE_MOVE_END"))
                    if self._digitando and args[1] == "input keyevent KEYCODE_ENTER":
                        campo = True
                    if xml is not None:
                        guarda.conferir_tela(xml, pacote, campo)
                    if self._painel and not colar:
                        self._consultar_painel(args)
                    if colar:
                        if guarda.foco(self.shell("dumpsys window"))[0] != antes:
                            raise guarda.Bloqueado("A janela mudou antes da cópia.")
                        try:
                            resposta = self._rodar(adb, "-s", serial, *args).decode().strip()
                        except (DeviceError, UnicodeError):
                            raise guarda.Bloqueado("O painel não recebeu o texto.") from None
                        if resposta != "Result: Bundle[{portal=OK}]":
                            raise guarda.Bloqueado("O painel não confirmou a cópia. Verifique a versão e a pausa.")
                        args = ("shell", "input keyevent KEYCODE_PASTE")
                        guarda.conferir(args)
                        self._consultar_painel(args)
                    if guarda.foco(self.shell("dumpsys window"))[0] != antes:
                        raise guarda.Bloqueado("Entrada bloqueada: a janela mudou. Confira a tela.")
                finally:
                    self._lendo_tela = False
            try:
                return self._rodar(adb, "-s", serial, *args, timeout=_prazo(args))
            except DeviceError as erro:
                try:
                    sumiu = serial not in self._candidatos()
                except DeviceError:
                    sumiu = True
                if not sumiu:
                    if "timed out" in str(erro):
                        raise DeviceError(f"{erro}. Se era uma ação, ela pode ter acontecido: confira a tela antes de repetir.") from erro
                    raise
                self.serial = None
                raise DeviceError(f"o Portal saiu da conexao no meio ({erro}). Confira a tela antes de repetir.") from erro

    def _jogo_direto(self, args: tuple[str, ...], pacote: str) -> bool:
        """Controle num app baixado e declarado em app_esperado: basta conferir a janela, sem ler o texto (2,5 s).

        App baixado nao restaura nem atualiza o sistema, e aviso do Android por cima troca a janela em foco.
        """
        if not guarda.so_controle(args) or self._esperado != pacote or not guarda.pode_ser_jogo(pacote):
            return False
        if pacote not in self._jogos and pacote in self.instalados():
            self._jogos.add(pacote)
        return pacote in self._jogos

    def ui_dump(self) -> str:
        # Não sobrescreve arquivos em /sdcard, inclusive durante snapshots.
        xml = self.shell(guarda.LER_TELA)
        if not xml.strip():
            raise DeviceError(
                "Android não retornou a tela. Vídeo ou animação em movimento costuma causar isso. Use screenshot para ver; "
                "para ler o texto, pause antes."
            )
        return xml

    def type_text(self, text: str) -> None:
        if text.isascii():
            super().type_text(text)
        else:
            self.shell(guarda.texto_unicode(text))

    def _consultar_painel(self, args: tuple[str, ...]) -> None:
        # Descoberta inicial por processo. Uma vez detectado, falha de comunicação bloqueia.
        if self._painel is None:
            if args == ("shell", guarda.DESCOBRIR):
                return
            resposta = self.shell(guarda.DESCOBRIR).strip()
            if resposta and not leitura.pacotes(resposta):
                raise guarda.Bloqueado("Não consegui consultar o painel.")
            self._painel = guarda.PAINEL in leitura.pacotes(resposta)
        if not self._painel:
            return
        match args:
            case ("shell", cmd) if cmd.startswith(("input ", guarda.COPIAR, guarda.EIXO)) or cmd in guarda.MIDIA.values():
                tipo = "tela"
            case ("shell", cmd) if cmd.startswith("am ") or cmd in guarda.TELAS_DO_JOGO.values():
                tipo = "apps"
            case ("shell", cmd) if cmd in guarda.AJUSTES_DO_PAINEL.values() and not cmd.endswith(" bateria"):
                tipo = "sistema"
            case ("install" | "uninstall", *_):
                tipo = "apps"
            case ("push" | "pull", *_):
                tipo = "arquivo"
            case ("reboot",):
                tipo = "sistema"
            case ("shell", cmd) if cmd.startswith(("cmd statusbar", "settings put", guarda.VOLUME + "--set")):
                tipo = "sistema"
            case _:
                tipo = "ler"
        if self._rapido is not False:
            resposta = self.shell(guarda.RAPIDO[tipo])
            sinais = [linha.strip() for linha in resposta.splitlines() if "PORTAL_MCP_" in linha]
            if sinais:
                if sinais == [f"PORTAL_MCP_03 {tipo} PAUSA"]:
                    raise guarda.Bloqueado("MCP pausado. Retome o acesso no painel do Portal.")
                if sinais != [f"PORTAL_MCP_03 {tipo} OK"]:
                    raise guarda.Bloqueado("Resposta ambígua do painel.")
                self._rapido = True
                return
            # Versões antigas ou processo encerrado pelo Android. Só o canal original pode liberar.
            if "nothing to dump" in resposta:
                self._rapido = False
        resultado = self.shell(guarda.CANAL[tipo]).strip()
        if resultado == "Result: Bundle[{portal=PAUSA}]":
            raise guarda.Bloqueado("MCP pausado. Retome o acesso no painel do Portal.")
        if resultado != "Result: Bundle[{portal=OK}]":
            raise guarda.Bloqueado("Sem resposta válida do painel do Portal.")

    def _autorizar(self, args: tuple[str, ...]) -> tuple[str, ...]:
        """Uma pergunta por comando sensível. Nenhuma aprovação passa pelo protocolo MCP."""
        match args:
            case ("install", "-r", caminho):
                apk, ficha = ficha_apk(caminho)
                acao = f"Instalar ou atualizar / Install or update: {ficha}"
            case ("uninstall", pacote):
                if pacote in (LAUNCHER, guarda.PAINEL):
                    raise guarda.Bloqueado("Não posso remover a tela inicial ou o painel.")
                acao = (
                    f"Desinstalar {NOMES.get(pacote, pacote)} ({pacote}) e apagar login, saves e dados desse app."
                    " / Uninstall it and erase its login, saves and data."
                )
            case ("shell", "settings put global adb_wifi_enabled 1"):
                acao = (
                    "Ligar a depuração por Wi-Fi. Use somente em uma rede de confiança."
                    " / Turn on Wi-Fi debugging. Only on a network you trust."
                )
            case ("reboot",):
                acao = (
                    "Reiniciar o Portal. Os apps serão fechados e a conexão USB voltará ao modo DualSense."
                    " / Restart the Portal. Apps close and USB goes back to DualSense."
                )
            case _:
                return args
        if not confirmar.perguntar(acao):
            raise guarda.Bloqueado("Ação recusada, expirada ou janela indisponível no PC. Não tente novamente sozinho.")
        self._consultar_painel(args)  # O dono pode ter pausado enquanto a janela estava aberta.
        if args[0] == "install":
            if ficha_apk(caminho) != (apk, ficha):
                raise guarda.Bloqueado("O APK mudou durante a confirmação.")
            return ("install", "-r", str(apk))
        return args

    # --- leitura -----------------------------------------------------------------------------------------------

    def prop(self, nome: str) -> str:
        return self.shell(f"getprop {nome}").strip()

    def menu(self) -> dict[str, str]:
        return leitura.apps_do_menu(
            self.shell(
                "cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER"
            )
        )

    def instalados(self) -> set[str]:
        return leitura.pacotes(self.shell("pm list packages -3"))

    def na_frente(self) -> str | None:
        return leitura.app_na_frente(self.shell("dumpsys window"))

    def gravar(self, segundos: int) -> Path:
        """Grava a tela e guarda o MP4 no PC. Nada fica no Portal."""
        if segundos not in guarda.GRAVAR:
            raise ValueError("use de 2 a 30 segundos")
        video = self._adb("exec-out", guarda.GRAVAR[segundos])
        if video[4:8] != b"ftyp":
            raise DeviceError("o Portal nao devolveu um video; a tela esta ligada?")
        RECEBIDOS.mkdir(parents=True, exist_ok=True)
        destino = RECEBIDOS / time.strftime("portal-%Y%m%d-%H%M%S.mp4")
        with destino.open("xb") as f:
            f.write(video)
        return destino

    def videos(self) -> list[leitura.Video]:
        return leitura.videos(self.shell("dumpsys SurfaceFlinger"))

    # --- apps -------------------------------------------------------------------------------------------------

    def resolver(self, app: str, entre: set[str]) -> str:
        """Aceita o nome do pacote ou o apelido ('YouTube')."""
        if app in entre:
            return app
        procura = app.strip().lower()
        achados = [p for p in sorted(entre) if procura and procura in NOMES.get(p, p).lower()]
        if len(achados) == 1:
            return achados[0]
        if achados:
            raise ValueError(f"{app!r} serve para mais de um app: {', '.join(achados)}")
        # So sugere: escolher pelo parecido poderia abrir ou tirar o app errado.
        nomes = {NOMES.get(p, p.rsplit(".", 1)[-1]).lower(): p for p in sorted(entre)}
        perto = [nomes[n] for n in difflib.get_close_matches(procura, nomes, 5)]
        raise ValueError(
            f"nao achei o app {app!r}. " + (f"Parecidos: {', '.join(perto)}. " if perto else "") + "Use apps para ver os pacotes."
        )

    def abrir(self, pacote: str) -> bool:
        """Abre e confere se ficou na frente."""
        saida = self.shell(f"am start -n {shlex.quote(self.menu()[pacote])}")
        if "Error" in saida:
            raise DeviceError(saida.strip())
        return self._esperar(lambda: self.na_frente() == pacote, 8)

    def _painel_na_frente(self) -> None:
        if guarda.PAINEL not in self.menu():
            raise DeviceError("o app Portal MCP nao esta instalado")
        if not self.abrir(guarda.PAINEL):
            raise DeviceError("o Portal MCP nao veio para a frente; a tela esta ligada e desbloqueada?")

    def ajuste_do_painel(self, pedido: str) -> str:
        """Pede ao app uma funcao dele. Devolve o que vier depois do OK, ou ''."""
        if pedido.startswith("abrir-"):
            self._painel_na_frente()
        resposta = self.shell(guarda.AJUSTES_DO_PAINEL[pedido]).strip()
        m = re.fullmatch(r"Result: Bundle\[\{portal=([A-Z_]+)(?: ([0-9:;,.\-]*))?\}\]", resposta)
        if not m:
            raise DeviceError("esta versao do app Portal MCP ainda nao faz isso; atualize o app")
        if m[1] == "PAUSA":
            raise guarda.Bloqueado("MCP pausado. Retome o acesso no painel do Portal.")
        if m[1] == "SEM_PERMISSAO":
            raise DeviceError("falta uma permissao do Android; o dono libera ao tocar nessa funcao uma vez, no app")
        if m[1] != "OK":
            raise DeviceError("o Android recusou a mudanca; nada garantido. Confira antes de repetir")
        return m[2] or ""

    def abrir_jogo(self, tela: str) -> bool:
        """Pede ao app a tela do jogo. Com ele na frente, o Android deixa o app abrir outra tela dele."""
        self._painel_na_frente()
        resposta = self.shell(guarda.TELAS_DO_JOGO[tela]).strip()
        if resposta == "Result: Bundle[{portal=PAUSA}]":
            raise guarda.Bloqueado("MCP pausado. Retome o acesso no painel do Portal.")
        if resposta != "Result: Bundle[{portal=OK}]":
            raise DeviceError("esta versao do app nao tem o jogo dentro; use abrir_app com o app de Remote Play")
        return self._esperar(lambda: re.search(r"mCurrentFocus=.*" + re.escape(guarda.JOGO_NO_PAINEL), self.shell("dumpsys window")) is not None, 8)

    def fechar(self, pacote: str) -> None:
        if pacote == guarda.PAINEL:
            raise guarda.Bloqueado("Feche o painel pelo próprio Portal.")
        self.shell(f"am force-stop {guarda.pacote(pacote)}")

    # --- Q-HEN ------------------------------------------------------------------------------------------------

    def alternar(self, tile: str, prop: str, ligado: bool) -> bool:
        """Toca no botao do Q-HEN uma vez so, e so se precisar. True = conferido no Portal.

        Os botoes so alternam, e setprop direto e negado ao adb. O painel tem que estar aberto: com ele fechado o
        Android guarda o toque e so entrega quando alguem abrir o painel (visto em 31/12/2026), e o botao mudaria
        sozinho depois. Por isso: abrir, ler de novo (pode haver toque guardado), tocar uma vez, conferir, fechar.
        """
        alvo = "1" if ligado else "0"

        def certo() -> bool:
            return (self.prop(prop) or "0") == alvo

        if certo():
            return True
        self.shell("cmd statusbar expand-settings")
        try:
            time.sleep(2)
            if certo():
                return True
            self.shell(f"cmd statusbar click-tile {tile}")
            return self._esperar(certo, 6)
        finally:
            # Sem cabo (USB Hub indo para DualSense) nao ha como fechar; o erro que vale e o de cima.
            with contextlib.suppress(DeviceError):
                self.shell("cmd statusbar collapse")

    @staticmethod
    def _esperar(condicao, segundos: float) -> bool:
        fim = time.monotonic() + segundos
        while True:
            if condicao():
                return True
            if time.monotonic() > fim:
                return False
            time.sleep(0.5)

    # --- arquivos ---------------------------------------------------------------------------------------------

    def existe(self, caminho: str) -> bool:
        try:
            self.shell(f"ls -lLd -- {shlex.quote(guarda.caminho_portal(caminho))}")
            return True
        except DeviceError as erro:
            if "No such file" in str(erro):
                return False
            raise

    def listar(self, pasta: str) -> str:
        return self.shell(f"ls -lAL -- {shlex.quote(guarda.caminho_portal(pasta))}")

    def tamanhos(self, pasta: str) -> str:
        return self.shell(guarda.tamanhos(pasta))

    def criar_pasta(self, caminho: str) -> str:
        comando, certo = guarda.criar_pasta(caminho), guarda.caminho_portal(caminho)
        if self.existe(certo):
            raise ValueError(f"ja existe no Portal: {certo}")
        self.shell(comando)
        return certo

    def mover(self, origem: str, destino: str) -> str:
        comando = guarda.mover(origem, destino)
        de, para = guarda.caminho_portal(origem), guarda.caminho_portal(destino)
        if not self.existe(de):
            raise ValueError(f"nao achei no Portal: {de}")
        if self.existe(para):
            raise ValueError(f"ja existe no Portal e eu nao passo por cima: {para}")
        if not self.existe(para.rsplit("/", 1)[0]):
            raise ValueError("a pasta de destino nao existe; use criar_pasta antes")
        self.shell(comando)
        if self.existe(de) or not self.existe(para):
            raise DeviceError("o Android nao confirmou a mudanca. Veja as duas pastas com ver_pasta antes de repetir.")
        return para

    def abrir_link(self, endereco: str) -> tuple[str, bool]:
        comando, app = guarda.link(endereco)
        if app not in self.menu():
            raise ValueError(f"{NOMES.get(app, app)} nao esta instalado no Portal")
        saida = self.shell(comando)
        if "Error" in saida:
            raise DeviceError(saida.strip())
        return app, self._esperar(lambda: self.na_frente() == app, 8)

    def enviar(self, origem: str, pasta: str) -> str:
        arquivo = Path(origem).resolve()
        if not arquivo.is_file() and not arquivo.is_dir() or not arquivo.name:
            raise ValueError(f"nao achei o arquivo ou a pasta no PC: {arquivo}")
        destino = guarda.caminho_portal(f"{guarda.caminho_portal(pasta)}/{arquivo.name}")
        if self.existe(destino):
            raise ValueError(f"ja existe no Portal e eu nao passo por cima: {destino}")
        itens = [arquivo] if arquivo.is_file() else [f for f in arquivo.rglob("*") if f.is_file()]
        if not itens:
            raise ValueError(f"a pasta esta vazia: {arquivo}")
        precisa = sum(f.stat().st_size for f in itens) / 1024**3
        disco = "/sdcard/Extra" if destino.startswith("/sdcard/Extra/") else "/sdcard"
        livre = leitura.espaco(self.shell(f"df -k {disco}"))["livre_gb"]
        if precisa > livre - 0.2:  # o Android passa mal com o disco cheio
            raise ValueError(f"nao cabe: sao {precisa:.1f} GB e o Portal tem {livre} GB livres")
        try:
            self._adb("push", str(arquivo), destino)
        except DeviceError as erro:
            raise DeviceError(f"{erro}. Pode ter ficado um pedaco em {destino}: confira com ver_pasta.") from erro
        return destino

    def buscar(self, caminho: str, pasta_pc: str | None = None, com_data: bool = False) -> Path:
        origem = guarda.caminho_portal(caminho)
        pasta = Path(pasta_pc).resolve() if pasta_pc else RECEBIDOS
        if com_data:
            pasta /= time.strftime("%Y-%m-%d_%H%M%S")
        # Nome vindo do Android pode ter caractere que o Windows nao aceita (ou ':' que vira outro fluxo do arquivo).
        destino = pasta / (re.sub(r'[<>:"|?*\\]', "_", origem.rsplit("/", 1)[-1]).rstrip(". ") or "arquivo")
        if destino.exists():
            raise ValueError(f"ja existe no PC e eu nao passo por cima: {destino}")
        pasta.mkdir(parents=True, exist_ok=True)
        self._adb("pull", origem, str(destino))
        return destino


def ficha_apk(caminho: str) -> tuple[Path, str]:
    """Confere que e um APK e devolve (arquivo, descricao com o SHA-256)."""
    apk = Path(caminho).resolve()
    if not apk.is_file() or apk.suffix.lower() != ".apk":
        raise ValueError(f"nao e um arquivo .apk: {apk}")
    valido = zipfile.is_zipfile(apk)
    if valido:
        with zipfile.ZipFile(apk) as pacote:
            valido = "AndroidManifest.xml" in pacote.namelist()
    if not valido:
        raise ValueError(f"o arquivo tem nome de APK mas nao e um APK: {apk}")
    with apk.open("rb") as f:
        soma = hashlib.file_digest(f, "sha256").hexdigest()
    return apk, f"{apk} ({max(apk.stat().st_size // 1024, 1)} KB, SHA-256 {soma})"

