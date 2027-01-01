"""A trava: lista fechada do que pode ser mandado ao adb. O que nao esta aqui nao roda.

E lista do que PODE, nao do que nao pode: um comando novo nasce bloqueado. Gravar sistema, root, fastboot,
particoes, slots e apagar dados nao tem entrada aqui, entao nao existe caminho para eles.
"""

import ipaddress
import posixpath
import re
import secrets
import shlex
import time


class Bloqueado(ValueError):
    """O comando nao esta na lista permitida."""


_PACOTE = r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+"
_COMPONENTE = _PACOTE + r"/[A-Za-z0-9_.$]+"
_LEITURA = {
    "dumpsys battery",
    "dumpsys thermalservice",
    "dumpsys SurfaceFlinger",
    "dumpsys window",
    "dumpsys power",
    "cmd wifi status",
    "df -k /sdcard",
    "pm list packages -3",
    "cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER",
    "settings get global adb_wifi_enabled",
    # Fixo no android-pilot: le a tela e tira so o arquivo temporario que ele mesmo criou.
    "uiautomator dump /sdcard/window_dump.xml > /dev/null && "
    "cat /sdcard/window_dump.xml && rm -f /sdcard/window_dump.xml",
}
_ACAO = {
    "cmd statusbar expand-settings",
    "cmd statusbar collapse",
    "settings put global adb_wifi_enabled 1",
    "cmd statusbar click-tile com.qhen/.UsbModeTileService",
    "cmd statusbar click-tile com.qhen/.PerfModeTileService",
}
_PADROES = [
    re.compile(p)
    for p in (
        r"getprop [a-z][A-Za-z0-9_.]*",
        r"input tap \d{1,4} \d{1,4}",
        r"input swipe \d{1,4} \d{1,4} \d{1,4} \d{1,4} \d{1,5}",
        r"input keyevent KEYCODE_[A-Z0-9_]+(?: KEYCODE_(?:FORWARD_)?DEL)*",
        r"am force-stop " + _PACOTE,
        r"cmd package resolve-activity --brief -c android\.intent\.category\.LAUNCHER " + _PACOTE,
    )
]


def pacote(nome: str) -> str:
    if not re.fullmatch(_PACOTE, nome):
        raise Bloqueado(f"nome de app invalido: {nome!r}")
    return nome


def caminho_portal(caminho: str) -> str:
    """So a area de arquivos do usuario (/sdcard), sem voltar pastas."""
    limpo = posixpath.normpath(caminho)
    if ".." in caminho.split("/") or any(ord(c) < 32 for c in caminho) or "\\" in caminho:
        raise Bloqueado(f"caminho invalido no Portal: {caminho!r}")
    if limpo != "/sdcard" and not limpo.startswith("/sdcard/"):
        raise Bloqueado("no Portal so mexo em arquivos dentro de /sdcard")
    return limpo


def _shell(comando: str) -> None:
    if comando in _LEITURA or comando in _ACAO or any(p.fullmatch(comando) for p in _PADROES):
        return
    # Com texto livre dentro: confere refazendo o comando com as aspas certas, que tem que dar identico.
    try:
        partes = shlex.split(comando)
    except ValueError:
        partes = []
    if len(partes) == 3 and partes[:2] == ["input", "text"]:
        if all(32 <= ord(c) <= 126 for c in partes[2]) and comando == f"input text {shlex.quote(partes[2])}":
            return
    if len(partes) == 4 and partes[0] == "ls" and partes[1] in ("-lLd", "-lAL") and partes[2] == "--":
        if caminho_portal(partes[3]) == partes[3] and comando == " ".join(partes[:3]) + " " + shlex.quote(partes[3]):
            return
    if len(partes) == 4 and partes[:3] == ["am", "start", "-n"] and re.fullmatch(_COMPONENTE, partes[3]):
        if comando == f"am start -n {shlex.quote(partes[3])}":
            return
    raise Bloqueado(f"comando fora da lista permitida do Portal: {comando[:120]!r}")


def conferir(args: tuple[str, ...]) -> None:
    """Levanta Bloqueado se os argumentos do adb (sem o '-s serie') nao estiverem na lista."""
    match args:
        case ("devices", "-l") | ("mdns", "services") | ("exec-out", "screencap -p") | ("reboot",):
            return
        case ("connect", endereco):
            ip, _, porta = endereco.partition(":")
            try:
                if ipaddress.IPv4Address(ip).is_private and 1024 <= int(porta) <= 65535:
                    return
            except ValueError:
                pass
        case ("shell", comando):
            return _shell(comando)
        case ("install", "-r", apk) if apk.lower().endswith(".apk") and not apk.startswith("-"):
            return
        case ("uninstall", nome) if re.fullmatch(_PACOTE, nome):
            return
        case ("push", origem, destino) if not origem.startswith("-") and caminho_portal(destino) == destino:
            return
        case ("pull", origem, destino) if not destino.startswith("-") and caminho_portal(origem) == origem:
            return
    raise Bloqueado(f"comando fora da lista permitida do Portal: adb {' '.join(args)[:120]}")


class Confirmacoes:
    """Acao que mexe de verdade sai em duas chamadas: a primeira so explica e da um codigo, a segunda faz.

    O codigo vale uma vez, por 10 minutos, e so para aquela acao exata.
    """

    VALIDADE = 600

    def __init__(self, relogio=time.monotonic) -> None:
        self._relogio = relogio
        self._abertos: dict[str, tuple[str, float]] = {}

    def exigir(self, acao: str, codigo: str | None) -> str | None:
        """None = pode fazer. Texto = o que mostrar ao dono antes."""
        if codigo:
            guardada, ate = self._abertos.pop(codigo.strip().upper(), ("", 0.0))
            if guardada != acao or self._relogio() > ate:
                raise Bloqueado("codigo de confirmacao errado, vencido ou de outra acao; peca de novo sem codigo")
            return None
        novo = secrets.token_hex(3).upper()
        self._abertos[novo] = (acao, self._relogio() + self.VALIDADE)
        return (
            f"AINDA NAO FIZ. Vai acontecer: {acao}.\n"
            f"Pergunte ao dono. So depois do sim dele, chame de novo com confirmacao={novo!r} (vale 10 minutos)."
        )
