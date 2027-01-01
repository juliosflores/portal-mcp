"""As ferramentas do Portal, somadas as de tela do android-pilot (snapshot, screenshot, tap, swipe, type, key)."""

import functools
import time
from typing import Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from android_pilot.device import DeviceError
from android_pilot.server import create_server

from . import leitura
from .guarda import Confirmacoes
from .portal import (
    LAUNCHER,
    NOMES,
    PROP_DESEMPENHO,
    PROP_USB,
    TILE_DESEMPENHO,
    TILE_USB,
    Portal,
    ficha_apk,
)

LE = ToolAnnotations(read_only_hint=True)
MEXE = ToolAnnotations(read_only_hint=False, destructive_hint=False)
SERIO = ToolAnnotations(read_only_hint=False, destructive_hint=True)


def criar(portal: Portal) -> MCPServer:
    mcp = create_server(portal)
    confirmacoes = Confirmacoes()

    def ferramenta(tipo: ToolAnnotations):
        def registrar(fn):
            @functools.wraps(fn)
            def chamada(*args, **kwargs):
                try:
                    return fn(*args, **kwargs)
                except (ValueError, DeviceError) as erro:
                    raise ToolError(str(erro)) from erro

            mcp.tool(annotations=tipo, structured_output=False)(chamada)
            return chamada

        return registrar

    @ferramenta(LE)
    def estado() -> str:
        """Portal: bateria, temperatura, espaco, Wi-Fi, app na tela, USB Hub e modo Desempenho. So le."""
        linhas = [f"Conexao com o PC: {portal.conexao()}"]

        def item(titulo: str, ler) -> None:
            # Um dado que falhou aparece como falha, e nao derruba os outros.
            try:
                linhas.append(f"{titulo}: {ler()}")
            except (ValueError, DeviceError) as erro:
                linhas.append(f"{titulo}: NAO CONSEGUI LER ({erro})")

        def bateria() -> str:
            b = leitura.bateria(portal.shell("dumpsys battery"))
            return f"{b['nivel']}%, {b['situacao']}"

        def temperaturas() -> str:
            t = leitura.temperaturas(portal.shell("dumpsys thermalservice"))
            return ", ".join(f"{k} {v} C" for k, v in sorted(t.items())) or "sem leitura"

        def espaco() -> str:
            e = leitura.espaco(portal.shell("df -k /sdcard"))
            return f"{e['livre_gb']} GB livres de {e['total_gb']} GB"

        def wifi() -> str:
            w = leitura.wifi(portal.shell("cmd wifi status"))
            if not w:
                return "desconectado"
            return f"{w['rede']} ({w['faixa']}), IP {w['ip']}, sinal {w['sinal_dbm']} dBm, {w['velocidade_mbps']} Mbps"

        def tela() -> str:
            acordada = "mWakefulness=Awake" in portal.shell("dumpsys power")
            frente = portal.na_frente()
            return f"{'ligada' if acordada else 'apagada'}, {NOMES.get(frente, frente) or 'nenhum app na frente'}"

        item("Bateria", bateria)
        item("Temperatura", temperaturas)
        item("Espaco", espaco)
        item("Wi-Fi", wifi)
        item("Tela", tela)
        item("USB Hub", lambda: _usb(portal))
        item("Desempenho", lambda: "ligado" if portal.prop(PROP_DESEMPENHO) == "1" else "desligado")
        return "\n".join(linhas)

    @ferramenta(LE)
    def video(segundos: int = 0) -> str:
        """Portal: resolucao REAL do video que esta tocando (SurfaceFlinger), nao a que o app diz. So le.

        segundos: acompanha por ate 40 s. Streaming comeca baixo e sobe em 12 a 20 s: use 25 antes de concluir
        que a qualidade e ruim.
        """
        inicio = time.monotonic()
        fim = inicio + min(max(segundos, 0), 40)
        vistos: list[str] = []
        while True:
            agora = " + ".join(map(str, portal.videos())) or "nenhum video na tela"
            if not vistos or vistos[-1].split(": ", 1)[1] != agora:
                vistos.append(f"{time.monotonic() - inicio:.0f}s: {agora}")
            if time.monotonic() + 2 > fim:
                break
            time.sleep(2)
        frente = portal.na_frente()
        dica = ""
        if "nenhum video" in vistos[-1]:
            dica = "\nAlguns apps desenham o video dentro da propria janela; esses nao da para medir assim."
        return f"App: {NOMES.get(frente, frente)}\n" + "\n".join(vistos) + dica

    @ferramenta(LE)
    def apps() -> str:
        """Portal: apps que abrem pelo menu, com o nome do pacote."""
        baixados = portal.instalados()
        return "\n".join(
            f"{NOMES.get(p, p)} = {p}{'' if p in baixados else ' (do sistema)'}" for p in sorted(portal.menu())
        )

    @ferramenta(MEXE)
    def abrir_app(app: str) -> str:
        """Portal: abre um app pelo nome ('YouTube') ou pacote. Toma a tela: se o dono estiver usando, avise antes."""
        pacote = portal.resolver(app, set(portal.menu()))
        nome = NOMES.get(pacote, pacote)
        if portal.abrir(pacote):
            return f"{nome} aberto e na frente"
        return f"Mandei abrir {nome}, mas quem esta na frente e {portal.na_frente()}. Veja a tela."

    @ferramenta(MEXE)
    def fechar_app(app: str) -> str:
        """Portal: fecha um app de vez. O que nao foi salvo nele se perde."""
        pacote = portal.resolver(app, set(portal.menu()))
        portal.fechar(pacote)
        return f"{NOMES.get(pacote, pacote)} fechado"

    @ferramenta(SERIO)
    def instalar_apk(arquivo_no_pc: str, confirmacao: str | None = None) -> str:
        """Portal: instala ou atualiza um APK do PC, mantendo os dados. Precisa do sim do dono (duas chamadas)."""
        apk, ficha = ficha_apk(arquivo_no_pc)
        if aviso := confirmacoes.exigir(f"instalar no Portal {ficha}", confirmacao):
            return aviso
        antes = portal.instalados()
        saida = portal._adb("install", "-r", str(apk)).decode(errors="replace")
        if "Success" not in saida:
            raise DeviceError(f"o Android recusou: {saida.strip()}")
        novos = portal.instalados() - antes
        return f"Instalado: {', '.join(sorted(novos)) or 'atualizacao de um app que ja existia'}"

    @ferramenta(SERIO)
    def desinstalar_app(app: str, confirmacao: str | None = None) -> str:
        """Portal: tira um app baixado e os dados dele. Precisa do sim do dono (duas chamadas)."""
        pacote = portal.resolver(app, portal.instalados())
        if pacote == LAUNCHER:
            raise ValueError("o Portal Launcher e a tela inicial do Portal; nao tiro por aqui")
        nome = NOMES.get(pacote, pacote)
        acao = f"desinstalar {nome} ({pacote}) e apagar login, saves e dados dele no Portal"
        if aviso := confirmacoes.exigir(acao, confirmacao):
            return aviso
        portal._adb("uninstall", pacote)
        if pacote in portal.instalados():
            raise DeviceError(f"{nome} continua instalado")
        return f"{nome} desinstalado"

    @ferramenta(LE)
    def ver_pasta(pasta: str = "/sdcard/Download") -> str:
        """Portal: lista uma pasta de /sdcard."""
        return portal.listar(pasta)

    @ferramenta(MEXE)
    def enviar_arquivo(arquivo_no_pc: str, pasta: str = "/sdcard/Download") -> str:
        """Portal: copia um arquivo do PC para uma pasta de /sdcard. Nunca passa por cima de arquivo que ja existe."""
        return f"Enviado para {portal.enviar(arquivo_no_pc, pasta)}"

    @ferramenta(MEXE)
    def buscar_arquivo(caminho: str, pasta_no_pc: str | None = None) -> str:
        """Portal: copia um arquivo ou pasta de /sdcard para o PC (padrao: pasta 'recebidos' do projeto)."""
        return f"Salvo em {portal.buscar(caminho, pasta_no_pc)}"

    @ferramenta(MEXE)
    def usb_hub(modo: Literal["DualSense", "USB-C"], aceito_perder_o_cabo: bool = False) -> str:
        """Portal: troca o botao 'USB Hub' do Q-HEN.

        DualSense: controles e luz funcionam, o cabo some do PC. USB-C: o cabo funciona, controles e luz param.
        Todo reinicio volta para DualSense.
        """
        usb_c = modo == "USB-C"
        if (portal.prop(PROP_USB) == "1") == usb_c:
            return f"USB Hub ja estava em {modo}"
        pelo_cabo = portal.conexao() == "cabo"
        if not usb_c and pelo_cabo and not aceito_perder_o_cabo:
            raise ValueError(
                "estou pelo cabo, e em DualSense o cabo cai. Use antes reconectar(via='wifi'); ou, se o dono so quer "
                "os controles de volta, repita com aceito_perder_o_cabo=true"
            )
        try:
            certo = portal.alternar(TILE_USB, PROP_USB, usb_c)
        except DeviceError:
            if usb_c or not pelo_cabo:
                raise
            return "Toquei em USB Hub e o cabo caiu, como esperado. Peca ao dono para ver se os controles voltaram."
        if not certo:
            raise DeviceError(f"toquei uma vez no USB Hub e ele nao mudou para {modo}; veja a tela antes de repetir")
        return f"USB Hub em {modo}. " + ("Controles e luz parados." if usb_c else "Controles e luz de volta.")

    @ferramenta(MEXE)
    def desempenho(ligado: bool) -> str:
        """Portal: modo Desempenho do Q-HEN (CPU e GPU no maximo). Esquenta e gasta mais bateria; reiniciar desliga."""
        if not portal.alternar(TILE_DESEMPENHO, PROP_DESEMPENHO, ligado):
            raise DeviceError("toquei uma vez em Desempenho e ele nao mudou; veja a tela antes de repetir")
        return f"Desempenho {'ligado' if ligado else 'desligado'}"

    @ferramenta(MEXE)
    def reconectar(via: Literal["auto", "cabo", "wifi"] = "auto") -> str:
        """Portal: refaz a conexao. 'auto' tenta o cabo e depois o Wi-Fi."""
        return f"Conectado por {portal.usar(via)}"

    @ferramenta(SERIO)
    def ligar_depuracao_wifi(confirmacao: str | None = None) -> str:
        """Portal: liga a 'Depuracao por Wi-Fi' usando o cabo, para depois trabalhar sem ele. Precisa do sim do dono."""
        ligada = portal.shell("settings get global adb_wifi_enabled").strip() == "1"
        if not ligada:
            acao = "ligar a Depuracao por Wi-Fi do Portal (so PC ja autorizado entra; use so na rede de casa)"
            if aviso := confirmacoes.exigir(acao, confirmacao):
                return aviso
            portal.shell("settings put global adb_wifi_enabled 1")
        if not portal._esperar(lambda: bool(portal.enderecos_wifi()), 12):
            raise DeviceError("o Portal nao se anunciou no Wi-Fi; pode haver uma pergunta na tela dele para aceitar")
        return f"Depuracao por Wi-Fi ligada. Conectado por {portal.usar('wifi')}"

    @ferramenta(SERIO)
    def reiniciar(confirmacao: str | None = None) -> str:
        """Portal: reinicia normal. Precisa do sim do dono (duas chamadas). O USB Hub volta para DualSense."""
        acao = "reiniciar o Portal (fecha tudo; o cabo some do PC ate tocar de novo em USB Hub)"
        if aviso := confirmacoes.exigir(acao, confirmacao):
            return aviso
        portal._adb("reboot")
        portal.serial = None
        return "Reiniciando. Em 1 a 2 minutos peca ao dono para tocar em USB Hub ate USB-C, ou ligar a Depuracao por Wi-Fi."

    return mcp


def _usb(portal: Portal) -> str:
    if portal.prop(PROP_USB) == "1":
        return "USB-C (cabo funciona; controles e luz parados)"
    return "DualSense (controles e luz funcionam; cabo nao aparece no PC)"
