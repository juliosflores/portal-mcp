"""O Portal de verdade: acha so o Portal do dono, passa tudo pela trava e sabe usar o Q-HEN."""

import contextlib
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

from . import guarda, leitura

RAIZ = Path(__file__).resolve().parent.parent
RECEBIDOS = RAIZ / "recebidos"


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


def achar_adb() -> str | None:
    """ADB_PATH, depois o instalado pelo winget. None deixa a base procurar no PATH."""
    if caminho := os.environ.get("ADB_PATH"):
        return caminho
    base = os.environ.get("LOCALAPPDATA", "")
    return next(iter(glob.glob(base + r"\Microsoft\WinGet\Packages\Google.PlatformTools*\platform-tools\adb.exe")), None)


class Portal(AdbDevice):
    """Um AdbDevice que so aceita o Portal do dono e so roda o que a trava deixa."""

    def __init__(self, adb: str | None = None, serie: str | None = None) -> None:
        super().__init__(adb, None)
        self.serie = serie or SERIE
        self._trava_conexao = threading.RLock()

    # --- conexao -----------------------------------------------------------------------------------------------

    def _adb_geral(self, *args: str) -> str:
        guarda.conferir(args)
        if self.adb_path is None:
            self.adb_path = _resolve_adb(self._pinned_adb)
        return _run(self.adb_path, *args, timeout=_LENTOS.get(args[0], 15)).decode(errors="replace")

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
            return _run(self.adb_path, "-s", endereco, "shell", "getprop ro.serialno").decode().strip() == self.serie
        except DeviceError:
            return False

    def enderecos_wifi(self) -> list[str]:
        """Onde o Portal anuncia a depuracao sem fio agora (a porta muda a cada vez)."""
        padrao = rf"^adb-{re.escape(self.serie)}\S*\s+_adb-tls-connect\._tcp\.?\s+(\d+\.\d+\.\d+\.\d+:\d+)\s*$"
        return re.findall(padrao, self._adb_geral("mdns", "services"), re.M)

    def conectar_wifi(self) -> str:
        """Conecta sem cabo; devolve o endereco."""
        with self._trava_conexao:
            for endereco in self.enderecos_wifi():
                self._adb_geral("connect", endereco)  # o adb responde 0 ate quando falha: quem decide e a conferencia
                if self._e_o_portal(endereco):
                    return endereco
        raise DeviceError("nao achei o Portal no Wi-Fi: a 'Depuracao por Wi-Fi' esta ligada nele e na mesma rede do PC?")

    def connect(self) -> tuple[str, str]:
        with self._trava_conexao:
            if self.serial is None:
                achado = next((s for s in self._candidatos() if self._e_o_portal(s)), None)
                if achado is None:
                    try:
                        achado = self.conectar_wifi()
                    except DeviceError as erro:
                        raise DeviceError(SEM_PORTAL) from erro
                self.serial = achado
            return self.adb_path, self.serial

    def usar(self, via: str) -> str:
        """Troca a conexao: 'cabo', 'wifi' ou 'auto'."""
        with self._trava_conexao:
            if via == "wifi":
                self._adb_geral("devices", "-l")  # acha o adb e acorda o servidor
                novo = next((s for s in self._candidatos() if s != self.serie and self._e_o_portal(s)), None)
                self.serial = novo or self.conectar_wifi()
            elif via == "cabo":
                if self.serie not in self._candidatos():
                    raise DeviceError(SEM_PORTAL)
                self.serial = self.serie
            else:
                self.serial = None
                self.connect()
            return self.conexao()

    def conexao(self) -> str:
        return "cabo" if self.connect()[1] == self.serie else "Wi-Fi"

    def _adb(self, *args: str) -> bytes:
        """O unico caminho ate o Portal. Nunca repete sozinho: uma acao poderia sair duas vezes."""
        guarda.conferir(args)
        adb, serial = self.connect()
        try:
            return _run(adb, "-s", serial, *args, timeout=_LENTOS.get(args[0], 15))
        except DeviceError as erro:
            try:
                sumiu = serial not in self._candidatos()
            except DeviceError:
                sumiu = True
            if not sumiu:
                raise
            self.serial = None
            raise DeviceError(f"o Portal saiu da conexao no meio ({erro}). Confira a tela antes de repetir.") from erro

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
        raise ValueError(
            f"{app!r} serve para mais de um app: {', '.join(achados)}" if achados else f"nao achei o app {app!r}"
        )

    def abrir(self, pacote: str) -> bool:
        """Abre e confere se ficou na frente."""
        saida = self.shell(f"am start -n {shlex.quote(self.menu()[pacote])}")
        if "Error" in saida:
            raise DeviceError(saida.strip())
        return self._esperar(lambda: self.na_frente() == pacote, 8)

    def fechar(self, pacote: str) -> None:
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

    def enviar(self, origem: str, pasta: str) -> str:
        arquivo = Path(origem).resolve()
        if not arquivo.is_file():
            raise ValueError(f"nao achei o arquivo no PC: {arquivo}")
        destino = guarda.caminho_portal(f"{guarda.caminho_portal(pasta)}/{arquivo.name}")
        if self.existe(destino):
            raise ValueError(f"ja existe no Portal e eu nao passo por cima: {destino}")
        self._adb("push", str(arquivo), destino)
        return destino

    def buscar(self, caminho: str, pasta_pc: str | None = None) -> Path:
        origem = guarda.caminho_portal(caminho)
        pasta = Path(pasta_pc).resolve() if pasta_pc else RECEBIDOS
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

