"""Relatorio de teste para colar numa issue publica do GitHub.

Regra de privacidade: so entra o que este arquivo monta, a partir de numero ou de valor de lista fechada. Nada do texto
que o Android devolve e copiado sem passar por um padrao, e mensagem de erro nunca entra: pode trazer serie, IP, nome de
rede, conta ou nome de arquivo. testes/test_relatorio.py poe dado pessoal em toda resposta e cobra que nada apareca.
"""

import platform
import re
from collections.abc import Callable

from android_pilot.device import DeviceError

from . import __version__, guarda, leitura
from .portal import PROP_DESEMPENHO, PROP_USB, Portal

VERSAO_QHEN = "dumpsys package com.qhen"
_NAO = "not reported"
_CONEXAO = {"cabo": "USB cable", "Wi-Fi": "Wi-Fi", "Tailscale": "Tailscale"}
_GRUPOS = {"bateria": "battery", "carcaca": "shell", "CPU": "CPU", "GPU": "GPU"}
# O que o PC nao consegue testar: fica para a pessoa marcar.
_A_MAO = (
    "Every button and both sticks in the controller test",
    "Rumble and adaptive triggers",
    "Sound on both sides, and headphones",
    "Touch screen grid",
    "A real game or stream, with the buttons sent by Claude",
)


def versao_painel(portal: Portal) -> str:
    """Resposta do comando 'teste' do painel: a versao, '' se o painel nao a informa. Pausa do dono levanta Bloqueado."""
    info = portal.shell(guarda.CANAL["teste"]).strip()
    if info == "Result: Bundle[{portal=PAUSA}]":
        raise guarda.Bloqueado("MCP pausado no painel.")
    m = re.fullmatch(r"Result: Bundle\[\{portal=OK_([0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3})\}\]", info)
    return m[1] if m else ""


def _so(padrao: str, texto: str) -> str:
    """O valor so passa se for inteiro do formato esperado."""
    texto = texto.strip()
    return texto if re.fullmatch(padrao, texto, re.ASCII) else _NAO


def gerar(portal: Portal, testar_rede: Callable[[], str]) -> str:
    """Relatorio em ingles (a issue e publica). So le: nao muda nada no Portal."""
    cabecalho = [
        "## Portal MCP test report",
        "",
        "Built to carry no serial number, IP address, Wi-Fi name, e-mail, account, app list or file name. Read it before posting.",
        "",
        f"- MCP server: {__version__} (Python {platform.python_version()}, {platform.system()} {platform.release()})",
    ]
    try:
        conexao = _CONEXAO.get(portal.conexao(), _NAO)
    except DeviceError:
        return "\n".join([*cabecalho, "- Connection: FAILED, the Portal was not found. Nothing else was tested."])

    linhas: list[tuple[str, bool, str]] = []

    def tentar(ler: Callable[[], str]) -> tuple[bool, str]:
        try:
            return True, ler()
        except Exception as erro:  # a mensagem do erro fica de fora de proposito
            # Pausa do dono e queda da conexao param tudo; testar_rede chega embrulhado em ToolError.
            if portal.serial is None or isinstance(erro, guarda.Bloqueado) or isinstance(erro.__cause__, guarda.Bloqueado):
                raise
            return False, "could not read"

    def valor(ler: Callable[[], str]) -> str:
        return tentar(ler)[1]

    def item(nome: str, ler: Callable[[], str]) -> None:
        linhas.append((nome, *tentar(ler)))

    painel = "not installed"
    portal.shell("getprop ro.product.model")  # a primeira consulta descobre se ha painel
    if portal._painel:
        painel = valor(lambda: versao_painel(portal) or "installed, version not reported")

    def qhen() -> str:
        m = re.search(r"^\s*versionName=(\S+)\s*$", portal.shell(VERSAO_QHEN), re.M)
        return _so(r"v?[0-9]{1,4}(\.[0-9]{1,6}){0,2}(-[a-z]{1,8}[0-9]{0,3})?", m[1] if m else "")

    cabecalho += [
        f"- Portal MCP app: {painel}",
        f"- Model: {valor(lambda: _so(r'PlayStation[ _]Portal', portal.prop('ro.product.model')))}",
        f"- Android: {valor(lambda: _so(r'[0-9]{1,2}([.][0-9]{1,2})?', portal.prop('ro.build.version.release')))}"
        f" (security patch {valor(lambda: _so(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}', portal.prop('ro.build.version.security_patch')))})",
        f"- Q-HEN app: {valor(qhen)}",
        f"- Connection: {conexao}",
    ]

    def bateria() -> str:
        return f"{leitura.bateria(portal.shell('dumpsys battery'))['nivel']}%"

    def temperatura() -> str:
        t = leitura.temperaturas(portal.shell("dumpsys thermalservice"))
        if not t:
            raise ValueError("sem leitura")
        return ", ".join(f"{_GRUPOS[k]} {v} C" for k, v in sorted(t.items()))

    def espaco() -> str:
        e = leitura.espaco(portal.shell("df -k /sdcard"))
        return f"{e['livre_gb']} GB free of {e['total_gb']} GB"

    def wifi() -> str:
        w = leitura.wifi(portal.shell("cmd wifi status"))
        if not w:
            return "not connected"
        faixa = "5 GHz" if w["faixa"].startswith("5") else "2.4 GHz"
        canal = f", channel {int(w['canal'])}" if w.get("canal") else ""
        return f"{faixa}{canal}, {w['sinal_dbm']} dBm, {w['velocidade_mbps']} Mbps"

    def rede() -> str:
        texto = testar_rede()
        m = re.search(r"media (\d+) ms, pior (\d+) ms, variacao (\d+) ms, perda (\d+)%", texto)
        if not m:
            raise ValueError("sem resposta")
        return f"average {m[1]} ms, worst {m[2]} ms, jitter {m[3]} ms, loss {m[4]}%"

    def foto() -> str:
        dados = portal.screenshot()  # a imagem nao sai daqui: so o tamanho
        if dados[:8] != b"\x89PNG\r\n\x1a\n" or len(dados) < 24:
            raise ValueError("sem imagem")
        return f"{int.from_bytes(dados[16:20])}x{int.from_bytes(dados[20:24])}"

    def texto_da_tela() -> str:
        portal.ui_dump()  # o texto lido e descartado
        return "readable"

    def controles() -> str:
        modelos = sorted(set(re.findall(r"product=0x([0-9a-f]{4})\b", portal.shell(guarda.CONTROLES))))
        if not modelos:
            return "no Sony controller listed (normal while USB Hub is in USB-C)"
        return ", ".join(f"054c:{m}" for m in modelos)

    def botoes() -> str:
        ajuda = portal.shell("cmd input help")
        sabe = {"hold": "--duration" in ajuda, "combine": "keycombination" in ajuda}
        if not all(sabe.values()):
            raise ValueError("sem suporte")
        return "hold and combine supported"

    def usb() -> str:
        modo = portal.prop(PROP_USB)
        return {"0": "DualSense", "1": "USB-C"}[modo] if modo in ("0", "1") else _NAO

    def bluetooth() -> str:
        ligado, conectados, _ = leitura.bluetooth(portal.shell(guarda.BLUETOOTH))
        return f"on, {len(conectados)} connected" if ligado else "off"

    def volume() -> str:
        atual, maximo = leitura.volume(portal.shell(guarda.VOLUME + "--get"))
        return f"{round(atual * 100 / maximo)}%"

    def brilho() -> str:
        return f"{round(int(portal.shell('settings get system screen_brightness').strip()) * 100 / 255)}%"

    def tempo() -> str:
        return f"{int(portal.shell('settings get system screen_off_timeout').strip()) // 60000} min"

    item("Battery", bateria)
    item("Temperature", temperatura)
    item("Storage", espaco)
    item("Wi-Fi", wifi)
    item("Ping to router", rede)
    item("Screenshot", foto)
    item("Screen text", texto_da_tela)
    item("App list", lambda: f"{len(portal.menu())} apps in the menu")
    item("Video layers", lambda: f"{len(portal.videos())} found")
    item("Controller", controles)
    item("Button commands", botoes)
    item("USB Hub mode", usb)
    item("Performance mode", lambda: "on" if portal.prop(PROP_DESEMPENHO) == "1" else "off")
    item("Bluetooth", bluetooth)
    item("Volume", volume)
    item("Brightness", brilho)
    item("Screen timeout", tempo)
    item("Apps closed by error since boot", lambda: str(len(leitura.erros(portal.shell(guarda.ERROS)))))

    falhas = sum(not certo for _, certo, _ in linhas)
    return "\n".join(
        [
            *cabecalho,
            "",
            "| Check | Result | Detail |",
            "|---|---|---|",
            *(f"| {nome} | {'pass' if certo else '**FAIL**'} | {detalhe} |" for nome, certo, detalhe in linhas),
            "",
            f"{len(linhas) - falhas} passed, {falhas} failed. 'pass' means the PC could read it, not that the hardware is fine.",
            "",
            "Needs a person (tick what you tried and say what happened):",
            *(f"- [ ] {t}" for t in _A_MAO),
        ]
    )
