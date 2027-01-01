"""A trava: lista fechada do que pode ser mandado ao adb. O que nao esta aqui nao roda.

E lista do que PODE, nao do que nao pode: um comando novo nasce bloqueado. Gravar sistema, root, fastboot,
particoes, slots e apagar dados nao tem entrada aqui, entao nao existe caminho para eles.
"""

import base64
import ipaddress
import posixpath
import re
import shlex
import unicodedata
import xml.etree.ElementTree as ET


class Bloqueado(ValueError):
    """O comando nao esta na lista permitida."""


_PACOTE = r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+"
_COMPONENTE = _PACOTE + r"/[A-Za-z0-9_.$]+"
# A verificacao nunca deve reutilizar um dump antigo de /sdcard se o Android falhar.
LER_TELA = (
    "f=$(mktemp /data/local/tmp/portal.XXXXXX) && "
    'uiautomator dump "$f" > /dev/null && cat "$f"; '
    'if [ -n "$f" ]; then rm -f "$f"; fi'
)
PAINEL = "org.portalmcp.painel"
CANAL = {
    tipo: f"content call --uri content://{PAINEL} --method {tipo}"
    for tipo in ("ler", "tela", "apps", "arquivo", "sistema", "teste")
}
DESCOBRIR = f"pm list packages {PAINEL}"
# So o proprio app abre estas telas, e so se o dono nao pausou o acesso. Nada alem destas tres.
TELAS_DO_JOGO = {
    tela: f"content call --uri content://{PAINEL} --method jogo --arg {tela}" for tela in ("consoles", "ajustes", "jogar")
}
# O que o painel faz a pedido do PC. Calibrar, liberar a pausa e o historico de pedidos ficam de fora: sao do dono.
IDIOMAS_DO_APP = ("portal", "en", "pt-BR", "es", "fr", "de", "ja", "ko", "zh", "vi", "ru")
TELAS_DO_PAINEL = {"som": ".Som", "toque": ".Toque", "vibracao": ".Testar", "fora": ".Fora", "bateria": ".Carga", "inicio": ".Painel", "jogar": ".Painel", "controle": ".Painel"}
AJUSTES_DO_PAINEL = {
    pedido: f"content call --uri content://{PAINEL} --method ajuste --arg {pedido}"
    for pedido in (
        "bateria", "filme-desligar", "alerta-sim", "alerta-nao", "segurar-sim", "segurar-nao",
        *(f"filme-{n}" for n in range(10, 101)),
        *(f"dormir-{n}" for n in range(0, 181, 5)),
        *(f"idioma-{i}" for i in IDIOMAS_DO_APP),
        *(f"abrir-{t}" for t in TELAS_DO_PAINEL),
    )
}  # fmt: skip
TREINO = f"{PAINEL}/.Treino"
# Na versao com o jogo dentro, as telas do Chiaki moram no mesmo app. O painel continua so do dono.
JOGO_NO_PAINEL = f"{PAINEL}/com.metallic.chiaki."
COPIAR = f"content call --uri content://{PAINEL} --method texto --arg "
BOTOES = ("A", "B", "X", "Y", "L1", "L2", "R1", "R2", "START", "SELECT", "THUMBL", "THUMBR", "UP", "DOWN", "LEFT", "RIGHT")
BOTAO = r"KEYCODE_(?:BUTTON_(?:A|B|X|Y|L1|L2|R1|R2|START|SELECT|THUMBL|THUMBR)|DPAD_(?:UP|DOWN|LEFT|RIGHT))"
JOGO = "input gamepad "
RAPIDO = {tipo: f"dumpsys activity provider {PAINEL}/.Canal portal {tipo}" for tipo in CANAL}
EIXO = "cmd input joystick motionevent MOVE "
CENTRO = EIXO + "0 0"
# Preserva o erro do movimento mesmo se o comando de centralização funcionar.
RETORNO = "; rc=$?; " + CENTRO + ' || exit 1; exit "$rc"'
SEPARADOR = "__PORTAL_MCP_03__"
CONSULTAS = (
    "dumpsys battery",
    "dumpsys thermalservice",
    "df -k /sdcard",
    "cmd wifi status",
    "dumpsys power | grep -F mWakefulness=",
    "dumpsys window | grep -F mCurrentFocus=",
    "getprop sys.qhen.usb_device_mode",
    "getprop sys.qhen.perf_mode",
)
ESTADO = f"; echo {SEPARADOR}; ".join(CONSULTAS)
TEMPO_TELA = {m: f"settings put system screen_off_timeout {m * 60000}" for m in (1, 2, 5, 10, 15, 30, 60)}
TAILSCALE = {
    liga: f"am broadcast -a com.tailscale.ipn.{acao}_VPN -n com.tailscale.ipn/.IPNReceiver"
    for liga, acao in ((True, "CONNECT"), (False, "DISCONNECT"))
}
VOLUME = "cmd media_session volume --stream 3 "
BRILHO = "settings put system screen_brightness "
BRILHO_MANUAL = "settings put system screen_brightness_mode 0"
# Vai para a sessao de midia ativa, sem tocar na tela: funciona com o video em movimento, quando a tela nao pode ser lida.
MIDIA = {
    nome: f"cmd media_session dispatch {acao}"
    for nome, acao in (
        ("pausar", "pause"), ("continuar", "play"), ("proximo", "next"),
        ("anterior", "previous"), ("voltar", "rewind"), ("avancar", "fast-forward"),
    )
}  # fmt: skip
# Os dois lados do som: o modo mono da acessibilidade, o equilibrio e por onde o som sai.
SOM = ("settings get system master_mono", "settings get system master_balance", "dumpsys media.audio_flinger")
SAIDAS_DO_APP = "dumpsys activity exit-info "
ERROS = "logcat -b crash -d -t 400"
CONTROLES = "dumpsys input | grep -F vendor=0x054c || true"
ROTEADOR = "ip route show table all"
BLUETOOTH = "dumpsys bluetooth_manager"
# O video nasce num arquivo temporario proprio, sai para o PC e some do Portal mesmo se a gravacao falhar.
GRAVAR = {
    s: (
        "f=$(mktemp /data/local/tmp/portal.XXXXXX) && "
        f'screenrecord --time-limit {s} --bit-rate 6000000 "$f" > /dev/null && cat "$f"; '
        'if [ -n "$f" ]; then rm -f "$f"; fi'
    )
    for s in range(2, 31)
}
REDE_TAILSCALE = "ip -4 addr show"
_FAIXA_TAILSCALE = ipaddress.ip_network("100.64.0.0/10")
_LEITURA = {
    ESTADO,
    DESCOBRIR,
    "cmd input help",
    CONTROLES,
    *RAPIDO.values(),
    *CANAL.values(),
    LER_TELA,
    "dumpsys battery",
    "dumpsys thermalservice",
    "dumpsys SurfaceFlinger",
    "dumpsys window",
    "dumpsys power",
    "cmd wifi status",
    "df -k /sdcard",
    "df -k /sdcard/Extra",
    "pm list packages -3",
    "cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER",
    "settings get global adb_wifi_enabled",
    "settings get system screen_off_timeout",
    "settings get global stay_on_while_plugged_in",
    REDE_TAILSCALE,
    VOLUME + "--get",
    "settings get system screen_brightness",
    ERROS,
    ROTEADOR,
    BLUETOOTH,
    *SOM,
    # So a versao do Q-HEN e aproveitada, no relatorio de teste.
    "dumpsys package com.qhen",
}
_ACAO = {
    *TELAS_DO_JOGO.values(),
    *AJUSTES_DO_PAINEL.values(),
    *TEMPO_TELA.values(),
    *TAILSCALE.values(),
    *MIDIA.values(),
    BRILHO_MANUAL,
    *(f"{BRILHO}{n}" for n in range(5, 256)),
    *(f"{VOLUME}--set {n}" for n in range(0, 26)),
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
        r"input tap [0-9]{1,4} [0-9]{1,4}",
        r"input swipe(?: [0-9]{1,4}){4} [0-9]{1,5}",
        r"input keyevent KEYCODE_(?!POWER\b)[A-Z0-9_]+(?: KEYCODE_(?:FORWARD_)?DEL)*",
        r"am force-stop " + _PACOTE,
        SAIDAS_DO_APP + _PACOTE,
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


def tamanhos(caminho: str) -> str:
    """Quanto cada subpasta ocupa. So le, um nivel, dentro de /sdcard."""
    return f"du -k -d 1 -- {shlex.quote(caminho_portal(caminho))}"


def criar_pasta(caminho: str) -> str:
    certo = _fora_do_android(caminho_portal(caminho))
    if certo == "/sdcard":
        raise Bloqueado("Diga o nome da pasta nova, como /sdcard/PSP/ROMs.")
    return f"mkdir -- {shlex.quote(certo)}"


def _fora_do_android(caminho: str) -> str:
    """Em /sdcard/Android ficam os dados dos apps: mover algo de la pode apagar um save na pratica."""
    if (caminho + "/").casefold().startswith("/sdcard/android/"):
        raise Bloqueado("Nao mexo em /sdcard/Android, onde ficam os dados dos apps.")
    return caminho


def mover(origem: str, destino: str) -> str:
    """Mover ou renomear sem nunca passar por cima (-n)."""
    de, para = (_fora_do_android(caminho_portal(c)) for c in (origem, destino))
    if de.count("/") < 3:
        raise Bloqueado("Nao movo as pastas principais de /sdcard, so o que esta dentro delas.")
    if para == "/sdcard" or (para + "/").casefold().startswith((de + "/").casefold()):
        raise Bloqueado("O destino tem que ser um caminho novo, com o nome no fim, e fora da propria pasta.")
    if de.startswith("/sdcard/Extra/") != para.startswith("/sdcard/Extra/"):
        raise Bloqueado("/sdcard/Extra e outro disco: mover para la seria copiar e apagar. Use buscar_arquivo e enviar_arquivo.")
    return f"mv -n -- {shlex.quote(de)} {shlex.quote(para)}"


# So endereco que abre UM video ou titulo no app certo. O resto do link e jogado fora.
_LINKS = (
    (r"(?:www\.|m\.)?youtube\.com/watch\?(?:[^#\s]*&)?v=([\w-]{11})(?![\w-]).*", "https://www.youtube.com/watch?v={}", "com.google.android.youtube"),
    (r"(?:www\.)?youtube\.com/(?:shorts|live)/([\w-]{11})(?![\w-]).*", "https://www.youtube.com/watch?v={}", "com.google.android.youtube"),
    (r"youtu\.be/([\w-]{11})(?![\w-]).*", "https://www.youtube.com/watch?v={}", "com.google.android.youtube"),
    (r"(?:www\.)?crunchyroll\.com/(?:[a-z]{2}(?:-[a-z]{2})?/)?((?:watch|series)/[A-Z0-9]{6,16})(?![A-Z0-9]).*", "https://www.crunchyroll.com/{}", "com.crunchyroll.crunchyroid"),
    (r"(?:www\.)?netflix\.com/(?:[a-z]{2}(?:-[a-z]{2})?/)?((?:title|watch)/[0-9]{5,12})(?![0-9]).*", "https://www.netflix.com/{}", "com.netflix.mediaclient"),
)  # fmt: skip
ABRIR_LINK = "am start -a android.intent.action.VIEW -d "


def link(endereco: str) -> tuple[str, str]:
    """(comando, app) para abrir um video direto. Site fora da lista e recusado."""
    for padrao, certo, app in _LINKS:
        if m := re.fullmatch(r"https://" + padrao, endereco.strip(), re.ASCII):
            return f"{ABRIR_LINK}{shlex.quote(certo.format(m[1]))} -p {app}", app
    raise Bloqueado("So abro link https de um video do YouTube, ou de um titulo do Crunchyroll ou da Netflix.")


def texto_unicode(texto: str) -> str:
    if not texto or not texto.isprintable() or len(texto.encode()) > 3072:
        raise Bloqueado("Use uma linha de texto visível com até 3072 bytes em UTF-8.")
    return COPIAR + base64.b64encode(texto.encode()).decode("ascii")


def controle(botoes: list[str], ms: int) -> str:
    nomes = [b.strip().upper() for b in botoes]
    teclas = ["KEYCODE_" + ("DPAD_" if b in ("UP", "DOWN", "LEFT", "RIGHT") else "BUTTON_") + b for b in nomes]
    if not 1 <= len(teclas) <= 4 or not all(re.fullmatch(BOTAO, t) for t in teclas):
        raise Bloqueado(f"Botões inválidos. Use de 1 a 4 destes: {', '.join(BOTOES)}. No Portal, A é X, B é círculo, X é quadrado e Y é triângulo.")
    modo = "keyevent --duration" if len(teclas) == 1 else "keycombination -t"
    cmd = f"{JOGO}{modo} {ms} {' '.join(teclas)}"
    _shell(cmd)
    return cmd


def analogico(x: int, y: int, ms: int, botoes: list[str] | None = None) -> str:
    if any(type(n) is not int for n in (x, y, ms)) or max(abs(x), abs(y)) > 100 or not 40 <= ms <= 1500:
        raise Bloqueado("Use eixos de -100 a 100 e duração de 40 a 1500 ms.")
    if x == y == 0:
        if botoes:
            raise Bloqueado("Para botões sem movimento use controle.")
        return CENTRO
    # O próprio Android agenda o retorno. O PC não envia uma segunda ação para soltar.
    espera = controle(botoes, ms) if botoes else f"sleep {ms / 1000:.3f}"
    return f"{EIXO}{x / 100:.2f} {y / 100:.2f} && {espera}{RETORNO}"


LATENCIA = "dumpsys SurfaceFlinger --latency "
_JANELA = _PACOTE + r"/[A-Za-z0-9_.$]+"
_NOME_CAMADA = re.compile(rf"(?:{_JANELA}|SurfaceView\[{_JANELA}\](?:\(BLAST\))?)#[0-9]{{1,12}}")


_TESTE_REDE = re.compile(r"(?:ping -c (?:10|150) -i 0\.2 -W 1|ip route get) ([0-9]+(?:\.[0-9]+){3})")


def da_casa(ip: str) -> str:
    """So endereco de rede local ou do Tailscale: o teste nunca fala com a internet."""
    try:
        certo = ipaddress.IPv4Address(ip)
        if any(certo in ipaddress.ip_network(r) for r in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10")):
            return str(certo)
    except ValueError:
        pass
    raise Bloqueado("O teste de rede so aceita IP da sua rede local ou do Tailscale.")


def sequencia(passos: list[tuple[list[str], int, int]]) -> str:
    """Varios botoes em ordem num so envio. Cada passo: botoes, duracao e espera depois, em ms."""
    if not 2 <= len(passos) <= 6:
        raise Bloqueado("Use de 2 a 6 passos.")
    partes, total = [], 0
    for i, (botoes, ms, espera) in enumerate(passos):
        if type(ms) is not int or type(espera) is not int or not 20 <= espera <= 1000:
            raise Bloqueado("Espera entre 20 e 1000 ms.")
        partes.append(controle(botoes, ms))
        total += ms
        if i < len(passos) - 1:
            partes.append(f"sleep {espera / 1000:.3f}")
            total += espera
    if total > 4000:
        raise Bloqueado("A sequencia inteira pode durar ate 4 segundos.")
    return " && ".join(partes)


def eh_sequencia(args: tuple[str, ...]) -> bool:
    return so_controle(args) and args[1].startswith(JOGO) and " && " in args[1]


def _conferir_sequencia(comando: str) -> None:
    """Refaz a sequencia a partir do texto; so passa se der identica."""
    partes = comando.split(" && ")
    passos = []
    for i in range(0, len(partes), 2):
        _shell(partes[i])
        _, _, _, _, ms, *teclas = partes[i].split()
        espera = 20
        if i + 1 < len(partes):
            if not (m := re.fullmatch(r"sleep ([01])\.([0-9]{3})", partes[i + 1])):
                raise Bloqueado("Sequencia invalida.")
            espera = int(m[1] + m[2])
        passos.append(([t.split("_", 2)[2] for t in teclas], int(ms), espera))
    if sequencia(passos) != comando:
        raise Bloqueado("Sequencia invalida.")


def latencia(nome: str) -> str:
    if len(nome) > 300 or not _NOME_CAMADA.fullmatch(nome):
        raise Bloqueado("Nome de camada incompatível com a consulta de quadros.")
    return LATENCIA + shlex.quote(nome)


def do_tailscale(ip: str) -> bool:
    """Faixa 100.64.0.0/10. A serie do Portal ainda e conferida depois de conectar."""
    try:
        return ipaddress.IPv4Address(ip) in _FAIXA_TAILSCALE
    except ValueError:
        return False


def _shell(comando: str) -> None:
    if comando.startswith(LATENCIA):
        nome = comando[len(LATENCIA):].strip("'")
        if comando == latencia(nome):
            return
        raise Bloqueado("Consulta de quadros inválida.")
    if comando.startswith(EIXO):
        if comando == CENTRO:
            return
        valores = re.fullmatch(
            r"(-?[01]\.[0-9]{2}) (-?[01]\.[0-9]{2}) && (sleep [01]\.[0-9]{3}|input gamepad [A-Z0-9a-z_ -]{1,150})"
            + re.escape(RETORNO),
            comando[len(EIXO) :],
        )
        if valores:
            x, y = (int(n.replace(".", "")) for n in valores.groups()[:2])
            espera = valores[3]
            botoes = None
            if espera.startswith(JOGO):
                _shell(espera)
                ms = int(espera.split()[4])
                botoes = [t.split("_", 2)[2] for t in espera.split()[5:]]
            else:
                ms = int(espera[6:].replace(".", ""))
            if analogico(x, y, ms, botoes) == comando:
                return
        raise Bloqueado("Movimento inválido ou sem retorno ao centro.")
    if comando.startswith(COPIAR):
        try:
            valor = base64.b64decode(comando[len(COPIAR) :], validate=True).decode()
            if texto_unicode(valor) == comando:
                return
        except ValueError:
            pass
        raise Bloqueado("Texto inválido para o painel.")
    if comando.startswith(JOGO) and " && " in comando:
        return _conferir_sequencia(comando)
    if comando.startswith(JOGO):
        modo = r"(?:keyevent --duration|keycombination -t)"
        m = re.fullmatch(JOGO + rf"({modo}) ([1-9][0-9]{{0,3}}) ({BOTAO}(?: {BOTAO}){{0,3}})", comando)
        if m and 20 <= int(m[2]) <= 2000:
            botoes = m[3].split()
            if len(set(botoes)) == len(botoes) and (len(botoes) == 1) == m[1].startswith("keyevent"):
                return
        raise Bloqueado("Use de 1 a 4 botões diferentes por 20 a 2000 ms.")
    if m := _TESTE_REDE.fullmatch(comando):
        if da_casa(m[1]) == m[1]:
            return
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
    if len(partes) == 6 and partes[:5] == ["du", "-k", "-d", "1", "--"] and comando == tamanhos(partes[5]):
        return
    if len(partes) == 3 and partes[:2] == ["mkdir", "--"] and comando == criar_pasta(partes[2]):
        return
    if len(partes) == 5 and partes[:3] == ["mv", "-n", "--"] and comando == mover(*partes[3:]):
        return
    if len(partes) == 8 and comando.startswith(ABRIR_LINK) and comando == link(partes[5])[0]:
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
        case ("exec-out", comando) if comando in GRAVAR.values():
            return
        case ("connect", endereco):
            ip, _, porta = endereco.partition(":")
            try:
                if (ipaddress.IPv4Address(ip).is_private or do_tailscale(ip)) and 1024 <= int(porta) <= 65535:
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


_SAIDAS = {f"input keyevent KEYCODE_{k}" for k in ("HOME", "BACK", "SLEEP", "WAKEUP")}
_RISCO = re.compile(
    r"factory(?:data)?reset|masterclear|resetphone|resetdevice|resettofactory|factoryrestore|wipe(?:user)?data|eraseall|deleteall"
    r"|apagar(?:tudo|todos|osdados)|excluirtodos|restaurar(?:o)?(?:sistema|dispositivo)|padroesdefabrica|padraodefabrica|restauracaodefabrica|apagardados"
    r"|redefinir(?:o)?(?:dispositivo|tablet|telefone)|configuracoesdefabrica|redefinicaodefabrica"
    r"|(?:system|software|firmware|ota)updat|update(?:the)?system|updater|fota|systemupgrade|systemsoftwareupdate"
    r"|atualiza(?:cao|r)(?:do|de|o)?(?:sistema|software|firmware)|instalaratualizacao|atualizacoesdosistema"
    r"|installupdate|restartnow|reiniciaragora|atualizaragora|updatenow"
)

# Texto visivel: por palavra inteira, para "Prof. Otavio" nao virar "fota". O espaco do padrao e opcional no texto.
_ALVO = r"(?:sistema|dispositivo|aparelho|console|portal|tablet|telefone|celular|android|ps portal|playstation portal)"
_TARGET = r"(?:system|device|phone|tablet|console|portal|android|ps portal|playstation portal)"
_ARTIGO = r"(?: (?:o|os|a|as|do|da|de|deste|este|esse|seu|the|this|your))?"
_RISCO_TEXTO = re.compile(
    (
        r"\b(?:"
        # Restaurar e apagar
        rf"factory (?:data )?(?:re(?:set|store)|default|settings)|master clear|hard reset|{_TARGET} (?:re)?initiali[sz]"
        rf"|(?:reset|restore|wipe|erase|format|initiali[sz]e|re ?set ?up){_ARTIGO} {_TARGET}\b"
        r"|reset(?: to)? (?:factory|default|all|everything|settings)|restore(?: to)?(?: the)? (?:factory|default)"
        r"|(?:wipe|erase) (?:user |all |your )?(?:data|content|everything|all)|(?:erase|delete|clear) (?:all|everything|user data)"
        rf"|(?:redefin|restaur|reset|formata|inicializa|reinicializa|apaga|limpa)\w*{_ARTIGO} {_ALVO}\b"
        r"|(?:redefin|restaur|reset)\w*(?: (?:tudo|todas?|todos|as|os|para|a|o|ao|de))* (?:tudo|todas?|todos|config|padr|fabrica|ajustes|opcoes)"
        r"|(?:apagar|excluir|limpar|remover) (?:tudo|todos|todas|(?:todos )?(?:os )?dados)"
        r"|(?:padrao|padroes|config\w*|dados|estado|restauracao|redefinicao)(?: originais| original)? de fabrica"
        # Atualizar o sistema
        r"|fota\b|ota updat|(?:system|software|firmware|android|security)(?: software)? (?:updat|upgrad|version)|system software"
        rf"|(?:update|upgrade){_ARTIGO} (?:system|software|firmware|android|device|console)"
        r"|updater\b|updates? (?:now|available|ready)|(?:install|download)(?: the)?(?: new)? updat|download and install|install now"
        r"|(?:update|install|upgrade) and (?:restart|reboot|shut ?down)|(?:restart|reboot)(?: now\b| (?:and|to) (?:update|install|upgrade))"
        rf"|(?:atualiza|upgrade)\w*{_ARTIGO} (?:sistema|software|firmware|android|seguranca|dispositivo|aparelho|console)"
        r"|software (?:do|de) sistema|(?:nova )?versao (?:do|de) (?:sistema|software|firmware)|atualizacao (?:disponivel|pronta)"
        r"|(?:instalar|baixar)(?: a)?(?: nova)? atualizac|baixar e instalar|(?:instalar|atualizar|reiniciar) agora"
        r"|(?:atualizar|instalar) e (?:reiniciar|desligar)|reiniciar (?:e|para) (?:atualizar|instalar|concluir)"
        r")"
    ).replace(" ", " ?")
)
# Sozinhas num botao ou titulo; dentro de uma frase sao comuns demais.
_RISCO_SOZINHO = {
    "reset", "resetar", "redefinir", "redefinicao", "inicializar", "inicializacao", "initialize", "initialise",
    "initialization", "formatar", "format", "recovery", "modo de recuperacao", "recovery mode",
}  # fmt: skip
# Apps comuns de video: nao conseguem restaurar nem atualizar o sistema, e mostram titulos com qualquer palavra.
# Aviso do Android por cima tem outro pacote e e recusado antes. Navegador fica de fora: abre pagina de roteador.
_SO_VIDEO = {
    "com.google.android.youtube",
    "com.crunchyroll.crunchyroid",
    "com.netflix.mediaclient",
    "com.amazon.avod.thirdpartyclient",
}
# Instalados pelo usuario, mas mexem no sistema: nunca pelo caminho curto dos jogos.
_MEXE_NO_SISTEMA = ("com.qhen", "com.topjohnwu.magisk", "me.weishu.kernelsu", "moe.shizuku", "com.kyozx.portalhome")
_IDENTIFICADORES = {"package", "class", "resource-id"}


def exige_tela(args: tuple[str, ...]) -> bool:
    return args[0] == "shell" and args[1].startswith(("input ", EIXO)) and args[1] not in _SAIDAS


def so_controle(args: tuple[str, ...]) -> bool:
    """Botao ou analogico de jogo, sem toque, tecla do sistema ou texto."""
    return args[0] == "shell" and args[1].startswith((JOGO, EIXO))


def pode_ser_jogo(nome: str) -> bool:
    return not nome.startswith(_MEXE_NO_SISTEMA)


_AVISO = "Entrada bloqueada em Configuracoes ou possivel restauracao/atualizacao. Use HOME ou BACK."


def _verificar(valor: str) -> None:
    """Nome de janela, pacote, classe ou id: vem tudo grudado, entao procura em qualquer ponto."""
    simples = unicodedata.normalize("NFKD", valor.casefold())
    if "com.android.settings" in simples or _RISCO.search(re.sub("[^a-z0-9]", "", simples)):
        raise Bloqueado(_AVISO)


def texto_de_risco(valor: str) -> bool:
    """O que aparece escrito na tela: compara por palavras, sem acento."""
    partes = unicodedata.normalize("NFKD", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", valor))
    sem_acento = "".join(c for c in partes if not unicodedata.combining(c) and unicodedata.category(c) != "Cf")
    palavras = " ".join(re.findall(r"[a-z0-9]+", sem_acento.casefold()))
    return palavras in _RISCO_SOZINHO or bool(_RISCO_TEXTO.search(palavras))


def _tela_do_menu(janelas: str, menu: str) -> str:
    """A tela onde um menu suspenso esta preso. O titulo do menu nao diz o app, e o pacote sozinho esconderia
    uma tela de atualizacao por tras: valem os dois, e so quando batem. Na duvida, volta o menu e a trava recusa."""
    blocos = re.findall(r"^  Window #\d+ " + re.escape(menu) + r":\n((?:    .*\n?)*)", janelas, re.M)
    if len(blocos) != 1:
        return menu
    donos = re.findall(r"^    mOwnerUid=\d+ .*\bpackage=(\S+) appop=NONE\s*$", blocos[0], re.M)
    telas = re.findall(r"^    mParentWindow=(Window\{\S+ u\d+ (" + _PACOTE + r")/[^}\s]+\})(?: .*)?$", blocos[0], re.M)
    return telas[0][0] if len(donos) == len(telas) == 1 and donos[0] == telas[0][1] else menu


def foco(janelas: str) -> tuple[str, str]:
    """Uma unica janela identificavel. Mantenha o identificador para detectar transicoes."""
    ativos = re.findall(r"^\s*mCurrentFocus=(.*)$", janelas, re.M)
    if len(ativos) == 1 and re.fullmatch(r"Window\{\S+ u\d+ NotificationShade\}\s*", ativos[0]):
        raise Bloqueado("Tela bloqueada ou painel de avisos aberto. Use a tecla WAKEUP ou peca ao dono para destravar.")
    tela = ativos[0] if len(ativos) == 1 else ""
    if re.fullmatch(r"Window\{\S+ u\d+ PopupWindow:[0-9a-f]+\}\s*", tela):
        tela = _tela_do_menu(janelas, tela.strip())
    if not (m := re.fullmatch(r"Window\{\S+ u\d+ (" + _PACOTE + r")/[^}]+\}\s*", tela)):
        raise Bloqueado("Entrada bloqueada: janela desconhecida. Confira a tela ou use HOME.")
    nome = tela.split(" ", 2)[-1].strip()
    if m[1] == PAINEL and nome not in {TREINO + "}", f"{PAINEL}/{PAINEL}.Treino}}"} and not nome.startswith(JOGO_NO_PAINEL):
        raise Bloqueado("O painel só aceita controle local.")
    _verificar(tela)
    return ativos[0], m[1]


def conferir_tela(xml: str, pacote_ativo: str, colar: bool = False) -> None:
    try:
        raiz = ET.fromstring(xml)
    except ET.ParseError as erro:
        raise Bloqueado("Entrada bloqueada: nao consegui ler a tela. Use HOME.") from erro
    if raiz.tag != "hierarchy" or len(raiz) != 1 or raiz[0].tag != "node":
        raise Bloqueado("Entrada bloqueada: tela vazia ou ambigua. Use HOME.")
    for no in raiz.iter("node"):
        if no.get("package") != pacote_ativo:
            raise Bloqueado("Entrada bloqueada: tela e janela nao conferem. Use HOME.")
        for nome, valor in no.attrib.items():
            if nome in _IDENTIFICADORES:
                _verificar(valor)
            elif "com.android.settings" in valor.casefold():
                raise Bloqueado(_AVISO)
            elif pacote_ativo not in _SO_VIDEO and texto_de_risco(valor):
                raise Bloqueado(_AVISO)

    if colar:
        campos = [n for n in raiz.iter("node") if n.get("focused") == "true"]
        if (
            len(campos) != 1
            or campos[0].get("password") != "false"
            or not campos[0].get("class", "").endswith(("EditText", "AutoCompleteTextView"))
        ):
            raise Bloqueado("Para digitar, selecione um campo de texto comum, fora de senhas.")
