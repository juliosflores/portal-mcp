"""As ferramentas do Portal, somadas as de tela do android-pilot (snapshot, screenshot, tap, swipe, type, key)."""

import functools
import re
import time
from typing import Annotated, Literal, NotRequired

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import ConfigDict, Field
from typing_extensions import TypedDict

from android_pilot.device import DeviceError
from android_pilot.server import INSTRUCTIONS, SCREENSHOT_SCALE, create_server

from . import __version__, guarda, leitura, ps5
from . import relatorio as relatorio_teste
from .portal import (
    LAUNCHER,
    NOMES,
    PROP_DESEMPENHO,
    PROP_USB,
    TILE_DESEMPENHO,
    TILE_USB,
    Portal,
)

LE = ToolAnnotations(read_only_hint=True)
MEXE = ToolAnnotations(read_only_hint=False, destructive_hint=False)
FIXA = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True)
SERIO = ToolAnnotations(read_only_hint=False, destructive_hint=True)

# O enum so orienta: a trava continua conferindo e aceita minusculas.
Botao = Annotated[str, Field(json_schema_extra={"enum": list(guarda.BOTOES)})]
Porcento = Annotated[int, Field(ge=0, le=100)]


class Passo(TypedDict):
    __pydantic_config__ = ConfigDict(extra="forbid")
    botoes: list[Botao]
    ms: NotRequired[int]
    espera: NotRequired[int]


# Trechos de pacote dos apps de jogo a distancia (a tela "Fora de casa" do app procura pelo nome).
_REMOTE_PLAY = ("chiaki", "remoteplay", "psplay", "pxplay", "qmaster")

# Quem usa so o MCP nao recebe a skill: o essencial vai aqui. O Claude Code corta em 4096 caracteres.
INSTRUCOES = (
    """\
Operates the owner's PlayStation Portal running Android (Q-HEN), over Wi-Fi or USB. Use it when they ask about "the Portal":
see the screen, open apps, play, move files, check battery, Wi-Fi or stream quality.

- Start with estado. Before a game or a stream, pronto_para_jogar. If the image stutters, testar_rede(demorado=true).
- Bug report or "help me test": diagnostico(relatorio=true) gives text with no personal data to paste in a GitHub issue. Show it to
  the owner; never post it yourself without their yes.
- The owner may be watching something. Tell them before taking the screen (abrir_app, treino, gravar_tela, tap).
- In a game always pass app_esperado with the exact package (see apps). A=cross, B=circle, X=square, Y=triangle.
- Controls and light dead: USB Hub is in USB-C. usb_hub("DualSense") brings them back; the cable then drops, so connect by Wi-Fi first.
- instalar_apk, desinstalar_app, reiniciar and ligar_depuracao_wifi need the owner's yes in chat, and they also answer a
  window on the PC. If they refuse or it times out, stop: do not retry and do not look for another way.
- Connection lost: reconectar. Never type passwords.

"""
    + INSTRUCTIONS
)


def criar(portal: Portal) -> MCPServer:
    mcp = create_server(
        portal, name="portal-mcp", version=__version__, instructions=INSTRUCOES, preparar_gesto=portal.preparar_gesto, alvo=portal.alvo
    )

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
    def diagnostico(relatorio: bool = False) -> str:
        """Mostra versão do MCP, conexão, painel e suporte a controles. Não retorna série, IP ou nome da rede.

        relatorio: testa tudo o que dá para testar pelo PC, só lendo, e devolve um texto em inglês, sem dado pessoal, para colar
        numa issue do GitHub. Leva alguns segundos."""
        if relatorio:
            return relatorio_teste.gerar(portal, testar_rede)
        linhas = [f"Portal MCP {__version__}", f"Conexão: {portal.conexao()}"]
        ajuda = portal.shell("cmd input help")
        linhas.append("Segurar botão: " + ("sim" if "--duration" in ajuda else "não detectado"))
        linhas.append("Combinar botões: " + ("sim" if "keycombination" in ajuda else "não detectado"))
        # So o modelo: a mesma linha traz o identificador unico do controle.
        modelos = sorted(set(re.findall(r"product=0x([0-9a-f]{4})\b", portal.shell(guarda.CONTROLES))))
        linhas.append("Controle Sony: " + (", ".join(f"054c:{m}" for m in modelos) or "não apareceu"))
        painel = "ausente nesta sessão"
        if portal._painel:
            painel = relatorio_teste.versao_painel(portal) or "conectado, versão não informada"
            linhas.append("Canal de pausa: " + ("rápido" if portal._rapido else "compatível"))
        return "\n".join([*linhas, f"Painel: {painel}"])

    @ferramenta(LE)
    def estado(incluir_rede: bool = False) -> str:
        """Portal: bateria, temperatura, espaco, Wi-Fi, app na tela, USB Hub e desempenho. Nome da rede e IP só com incluir_rede."""
        linhas = [f"Conexao com o PC: {portal.conexao()}"]

        partes = portal.shell(guarda.ESTADO).split(guarda.SEPARADOR)
        if len(partes) != len(guarda.CONSULTAS):
            raise DeviceError("Resposta de estado incompleta.")
        bat, term, disco, rede, energia, janela, usb, desempenho = (t.strip() for t in partes)

        def item(titulo: str, ler) -> None:
            # Um dado que falhou aparece como falha, e nao derruba os outros.
            try:
                linhas.append(f"{titulo}: {ler()}")
            except (ValueError, DeviceError) as erro:
                linhas.append(f"{titulo}: NAO CONSEGUI LER ({erro})")

        def bateria() -> str:
            b = leitura.bateria(bat)
            return f"{b['nivel']}%, {b['situacao']}" + (f", saude {b['saude']}" if b["saude"] else "")

        def temperaturas() -> str:
            t = leitura.temperaturas(term)
            return ", ".join(f"{k} {v} C" for k, v in sorted(t.items())) or "sem leitura"

        def espaco() -> str:
            e = leitura.espaco(disco)
            try:
                x = leitura.extra(portal.shell("df -k /sdcard/Extra"))
            except (ValueError, DeviceError):
                x = None
            mais = f"; em /sdcard/Extra, {x['livre_gb']} de {x['total_gb']} GB livres" if x else ""
            return f"{e['livre_gb']} GB livres de {e['total_gb']} GB{mais}"

        def wifi() -> str:
            w = leitura.wifi(rede)
            if not w:
                return "desconectado"
            detalhes = f"{w['rede']}, IP {w['ip']}, " if incluir_rede else ""
            canal = f", canal {w['canal']}" if w.get("canal") else ""
            return f"{detalhes}{w['faixa']}{canal}, sinal {w['sinal_dbm']} dBm, {w['velocidade_mbps']} Mbps"

        def tela() -> str:
            if "mWakefulness=" not in energia:
                raise ValueError("estado da tela ausente")
            acordada = "mWakefulness=Awake" in energia
            frente = leitura.app_na_frente(janela)
            return f"{'ligada' if acordada else 'apagada'}, {NOMES.get(frente, frente) or 'nenhum app na frente'}"

        item("Bateria", bateria)
        item("Temperatura", temperaturas)
        item("Espaco", espaco)
        item("Wi-Fi", wifi)
        item("Tela", tela)
        item("USB Hub", lambda: _usb(usb))
        item("Desempenho", lambda: "ligado" if desempenho == "1" else "desligado")
        return "\n".join(linhas)

    @ferramenta(LE)
    def video(segundos: int = 0) -> str:
        """Portal: mede o recorte de origem e a área exibida de camadas SurfaceView. Não confirma o formato do stream.

        segundos: acompanha por ate 40 s. Streaming comeca baixo e sobe em 12 a 20 s: use 25 antes de concluir
        que a qualidade e ruim.
        """
        inicio = time.monotonic()
        fim = inicio + min(max(segundos, 0), 40)
        amostras = []
        frente = portal.na_frente()
        while True:
            camadas = portal.videos()
            agora = time.monotonic()
            amostras.append((agora - inicio, camadas))
            if agora + 2 > fim:
                break
            time.sleep(2)
        if portal.na_frente() != frente:
            raise DeviceError("O app mudou durante a medição. Não atribuí os dados a outro app.")
        return f"App: {NOMES.get(frente, frente)}\n" + leitura.relatorio_video(amostras, frente)

    @ferramenta(LE)
    def quadros(segundos: Annotated[int, Field(ge=1, le=10)] = 3, janela: bool = False) -> str:
        """Mede a cadência de apresentação por 1 a 10 s, sem capturas ou alteração das estatísticas.
        Prefere uma SurfaceView única. janela=True mede a interface inteira, inclusive animações."""
        if not 1 <= segundos <= 10:
            raise ValueError("Escolha de 1 a 10 segundos.")
        app = portal.na_frente()
        if not app:
            raise DeviceError("Não identifiquei o app em primeiro plano.")

        def camada():
            return leitura.camada_de_quadros(portal.shell("dumpsys SurfaceFlinger"), app, janela)

        nome = camada()
        consulta = guarda.latencia(nome)
        leituras = [leitura.tempos_apresentacao(portal.shell(consulta))]
        inicio = time.monotonic()
        while True:
            restante = segundos - (time.monotonic() - inicio)
            if restante <= 0 and len(leituras) > 1:
                break
            time.sleep(min(0.5, max(0, restante)))
            if portal.na_frente() != app:
                raise DeviceError("O app mudou durante a coleta. Medição descartada.")
            leituras.append(leitura.tempos_apresentacao(portal.shell(consulta)))
        tempo = time.monotonic() - inicio
        if camada() != nome or portal.na_frente() != app:
            raise DeviceError("A camada mudou durante a coleta. Medição descartada.")
        return leitura.relatorio_quadros(leituras, not nome.startswith("SurfaceView["), tempo)

    @ferramenta(LE)
    def apps() -> str:
        """Portal: apps que abrem pelo menu, com o nome do pacote."""
        baixados = portal.instalados()
        return "\n".join(
            f"{NOMES.get(p, p)} = {p}{'' if p in baixados else ' (do sistema)'}" for p in sorted(portal.menu())
        )

    @ferramenta(MEXE)
    def jogar(tela: Literal["jogar", "consoles", "ajustes"] = "jogar") -> str:
        """Portal: abre o PS5, a lista de consoles ou os ajustes do jogo, na versao do app que traz o jogo. Toma a tela.

        'jogar' conecta de verdade e pode acordar o PS5; avise o dono antes.
        """
        if portal.abrir_jogo(tela):
            return f"Aberto: {tela}. Veja com screenshot."
        return f"Pedi {tela}, mas a tela do jogo nao apareceu. Veja a tela; nao repita."

    @ferramenta(MEXE)
    def modo_filme(ligar: bool, brilho: Annotated[int, Field(ge=10, le=100)] = 50) -> str:
        """Portal: modo filme do app. Baixa o brilho, apaga a tela em 1 min e, ao desligar ou reiniciar, devolve tudo como estava."""
        portal.ajuste_do_painel(f"filme-{brilho}" if ligar else "filme-desligar")
        return f"Modo filme ligado, brilho em {brilho}%" if ligar else "Modo filme desligado; os ajustes voltaram"

    @ferramenta(MEXE)
    def hora_de_dormir(minutos: Annotated[int, Field(ge=0, le=180, multiple_of=5)]) -> str:
        """Portal: pausa o video ou a musica daqui a tantos minutos (de 5 em 5). 0 desmarca."""
        portal.ajuste_do_painel(f"dormir-{minutos}")
        return f"Vai pausar daqui a {minutos} min" if minutos else "Hora de dormir desmarcada"

    @ferramenta(LE)
    def historico_bateria() -> str:
        """Portal: bateria das ultimas 24 h (de 15 em 15 min) e quanto gasta por hora com a tela apagada."""
        espera, _, pontos = portal.ajuste_do_painel("bateria").partition(";")
        linhas = []
        for ponto in pontos.split(",") if pontos else []:
            atras, nivel, carga, tela = ponto.split(":")
            linhas.append(f"{atras} min atras: {nivel}%" + (" carregando" if carga == "1" else "") + (" tela acesa" if tela == "1" else ""))
        gasto = "ainda sem 1 h anotada" if not espera or float(espera) < 0 else f"{espera}% por hora"
        return "\n".join([f"Com a tela apagada: {gasto}", *(linhas or ["Nada anotado ainda"])])

    @ferramenta(MEXE)
    def ajuste_app(
        alerta_80: bool | None = None,
        segurar_apps_ao_acordar: bool | None = None,
        idioma: Literal["portal", "en", "pt-BR", "es", "fr", "de", "ja", "ko", "zh", "vi", "ru"] | None = None,
    ) -> str:
        """Portal: opcoes do app Portal MCP. Aviso de carga em 80%, segurar apps que abrem sozinhos ao acordar, idioma."""
        feito = []
        for nome, valor in (("alerta", alerta_80), ("segurar", segurar_apps_ao_acordar)):
            if valor is not None:
                portal.ajuste_do_painel(f"{nome}-{'sim' if valor else 'nao'}")
                feito.append(f"{nome}: {'ligado' if valor else 'desligado'}")
        if idioma is not None:
            portal.ajuste_do_painel(f"idioma-{idioma}")
            feito.append(f"idioma: {idioma}")
        return "; ".join(feito) or "Nada pedido: escolha uma opcao"

    @ferramenta(MEXE)
    def tela_de_teste(tela: Literal["inicio", "jogar", "controle", "som", "toque", "vibracao", "fora", "bateria"]) -> str:
        """Portal: abre no app a tela de som, toque, vibracao e gatilhos, jogar fora de casa ou bateria e cabo.

        inicio, jogar e controle sao as abas do painel; abrir uma delas fecha o jogo que estiver por cima. Pergunte antes.

        So abre: quem toca, ouve e sente e o dono. Calibrar fica so com ele.
        """
        portal.ajuste_do_painel(f"abrir-{tela}")
        return f"Pedi a tela {tela}. Veja com screenshot; o teste e com o dono."

    @ferramenta(MEXE)
    def abrir_app(app: str) -> str:
        """Portal: abre um app pelo nome ('YouTube') ou pacote. Toma a tela: se o dono estiver usando, avise antes."""
        pacote = portal.resolver(app, set(portal.menu()))
        nome = NOMES.get(pacote, pacote)
        if portal.abrir(pacote):
            return f"{nome} aberto e na frente"
        return f"Mandei abrir {nome}, mas quem esta na frente e {portal.na_frente()}. Veja a tela."

    @ferramenta(MEXE)
    def abrir_link(endereco: str) -> str:
        """Portal: abre direto um video do YouTube, ou um titulo do Crunchyroll ou da Netflix, pelo link https. Outros sites sao
        recusados. Toma a tela: se o dono estiver usando, avise antes."""
        app, certo = portal.abrir_link(endereco)
        nome = NOMES.get(app, app)
        return f"Link aberto no {nome}. Confira a tela." if certo else f"Mandei abrir no {nome}, mas ele nao ficou na frente. Veja a tela."

    @ferramenta(LE)
    def ps5_na_rede() -> str:
        """PS5: diz se esta ligado, em repouso ou sem responder na rede do PC. Nao acorda o PS5. Use quando o Remote Play nao conecta."""
        achados = ps5.procurar()
        if not achados:
            return (
                "Nenhum PS5 respondeu. Pode estar desligado de vez, em outra rede, em repouso sem ficar conectado a internet, "
                "ou o firewall do PC barrou a resposta. O PC precisa estar na rede de casa."
            )
        return "\n".join(f"PS5{f' {n}' if len(achados) > 1 else ''}: {s}" for n, s in enumerate(achados, 1))

    @ferramenta(SERIO)
    def fechar_app(app: str) -> str:
        """Portal: fecha um app de vez. O que nao foi salvo nele se perde."""
        pacote = portal.resolver(app, set(portal.menu()))
        portal.fechar(pacote)
        return f"{NOMES.get(pacote, pacote)} fechado"

    @ferramenta(SERIO)
    def instalar_apk(arquivo_no_pc: str) -> str:
        """Portal: instala ou atualiza um APK do PC, mantendo os dados. Precisa do sim do dono e da janela do Windows."""
        antes = portal.instalados()
        saida = portal._adb("install", "-r", arquivo_no_pc).decode(errors="replace")
        if "Success" not in saida:
            raise DeviceError(f"o Android recusou: {saida.strip()}")
        try:
            novos = portal.instalados() - antes
        except DeviceError:
            return "Instalado, mas nao consegui conferir a lista de apps. Nao repita."
        return f"Instalado: {', '.join(sorted(novos)) or 'atualizacao de um app que ja existia'}"

    @ferramenta(SERIO)
    def desinstalar_app(app: str) -> str:
        """Portal: tira um app baixado e os dados dele. Precisa do sim do dono e da janela do Windows."""
        pacote = portal.resolver(app, portal.instalados())
        if pacote == LAUNCHER:
            raise ValueError("o Portal Launcher e a tela inicial do Portal; nao tiro por aqui")
        nome = NOMES.get(pacote, pacote)
        portal._adb("uninstall", pacote)
        try:
            continua = pacote in portal.instalados()
        except DeviceError:
            return f"O Android aceitou tirar {nome}, mas nao consegui conferir. Nao repita; veja com apps."
        if continua:
            raise DeviceError(f"{nome} continua instalado")
        return f"{nome} desinstalado"

    @ferramenta(LE)
    def ver_pasta(
        pasta: str = "/sdcard/Download", buscar: str = "", limite: Annotated[int, Field(ge=1, le=500)] = 100, tamanhos: bool = False
    ) -> str:
        """Portal: lista uma pasta de /sdcard, com tamanho e data. buscar filtra pelo nome.

        tamanhos: em vez disso, quanto cada subpasta ocupa, da maior para a menor. Para achar o que enche o disco."""
        itens = leitura.tamanhos(portal.tamanhos(pasta), guarda.caminho_portal(pasta)) if tamanhos else leitura.pasta(portal.listar(pasta))
        achados = [i for i in itens if buscar.casefold() in i.casefold()]
        if not achados:
            return "Nada com esse nome" if itens else "Pasta vazia"
        corte = f"\nMostrando {limite} de {len(achados)}. Use buscar para filtrar." if len(achados) > limite else ""
        return "\n".join(achados[:limite]) + corte

    @ferramenta(MEXE)
    def criar_pasta(pasta: str) -> str:
        """Portal: cria uma pasta nova em /sdcard. A pasta de cima ja tem que existir."""
        return f"Pasta criada: {portal.criar_pasta(pasta)}"

    @ferramenta(SERIO)
    def mover_arquivo(caminho: str, destino: str) -> str:
        """Portal: move ou renomeia um arquivo ou pasta em /sdcard. destino e o caminho completo, com o nome no fim. Nunca passa por
        cima, nao mexe em /sdcard/Android nem nas pastas principais."""
        return f"Agora esta em {portal.mover(caminho, destino)}"

    @ferramenta(MEXE)
    def enviar_arquivo(arquivo_no_pc: str, pasta: str = "/sdcard/Download") -> str:
        """Portal: copia um arquivo ou uma pasta inteira do PC para uma pasta de /sdcard. Confere o espaco. Nunca passa por cima de arquivo que ja existe."""
        return f"Enviado para {portal.enviar(arquivo_no_pc, pasta)}"

    @ferramenta(MEXE)
    def buscar_arquivo(caminho: str, pasta_no_pc: str | None = None, com_data: bool = False) -> str:
        """Portal: copia um arquivo ou pasta de /sdcard para o PC (padrao: pasta 'recebidos' do projeto).

        com_data guarda numa pasta com dia e hora: use para copia de saves, como /sdcard/PSP/SAVEDATA do PPSSPP. Save que o
        jogo guarda na area interna dele nao da para copiar.
        """
        return f"Salvo em {portal.buscar(caminho, pasta_no_pc, com_data)}"

    @ferramenta(FIXA)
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

    @ferramenta(FIXA)
    def desempenho(ligado: bool) -> str:
        """Portal: modo Desempenho do Q-HEN (CPU e GPU no maximo). Esquenta e gasta mais bateria; reiniciar desliga."""
        if not portal.alternar(TILE_DESEMPENHO, PROP_DESEMPENHO, ligado):
            raise DeviceError("toquei uma vez em Desempenho e ele nao mudou; veja a tela antes de repetir")
        return f"Desempenho {'ligado' if ligado else 'desligado'}"

    @ferramenta(MEXE)
    def reconectar(via: Literal["auto", "cabo", "wifi", "tailscale"] = "auto", porta: int | None = None) -> str:
        """Portal: refaz a conexao. 'auto' tenta o cabo, o Wi-Fi e depois o Tailscale.

        porta: so para tailscale, quando a porta da Depuracao por Wi-Fi mudou (o dono le na tela do Portal).
        """
        if porta is not None and via != "tailscale":
            raise ValueError("porta so vale com via='tailscale'")
        return f"Conectado por {portal.usar(via, porta)}"

    @ferramenta(FIXA)
    def tailscale(ligado: bool) -> str:
        """Portal: liga ou desliga o Tailscale que ja esta instalado e com a conta aberta. Se o app estiver parado, aparece na tela e volta."""
        if not ligado and portal.conexao() == "Tailscale":
            raise ValueError("estou conectado pelo Tailscale; use antes reconectar(via='wifi')")
        if not portal.mudar_tailscale(ligado):
            raise DeviceError("o Tailscale nao mudou; o dono precisa abrir o app e conferir a conta ou a permissao de VPN")
        if not ligado:
            return "Tailscale desligado"
        anotado = portal.guardar_tailscale()
        return "Tailscale ligado" + ("; endereco anotado para reconectar de fora" if anotado else "; nao consegui anotar a porta")

    @ferramenta(FIXA)
    def tempo_de_tela(minutos: Literal[1, 2, 5, 10, 15, 30, 60] | None = None) -> str:
        """Portal: le (sem minutos) ou muda quanto tempo sem uso ate a tela apagar (e pedir a senha, se houver). Nao mexe na senha.

        Tempo longo gasta bateria e deixa o Portal aberto para quem pegar.
        """
        consulta = "settings get system screen_off_timeout"
        antes = portal.shell(consulta).strip()
        if minutos is None:
            if not antes.isdigit():
                raise DeviceError("o Android nao informou o tempo de tela")
            return f"A tela apaga depois de {int(antes) // 60000} min sem uso"
        portal.shell(guarda.TEMPO_TELA[minutos])
        if portal.shell(consulta).strip() != str(minutos * 60000):
            raise DeviceError("o Android nao aceitou o novo tempo de tela")
        era = f"{int(antes) // 60000} min" if antes.isdigit() else "desconhecido"
        return f"A tela apaga depois de {minutos} min sem uso (antes: {era})"

    @ferramenta(FIXA)
    def brilho(porcento: Annotated[int, Field(ge=2, le=100)] | None = None) -> str:
        """Portal: le o brilho da tela (sem porcento) ou muda, de 2 a 100%. Abaixar economiza bateria."""
        if porcento is None:
            atual = portal.shell("settings get system screen_brightness").strip()
            if not atual.isdigit():
                raise DeviceError("o Android nao informou o brilho")
            return f"Brilho em {round(int(atual) * 100 / 255)}%"
        if not 2 <= porcento <= 100:
            raise ValueError("use de 2 a 100")
        alvo = max(5, round(porcento * 255 / 100))
        portal.shell(guarda.BRILHO_MANUAL)
        portal.shell(f"{guarda.BRILHO}{alvo}")
        if portal.shell("settings get system screen_brightness").strip() != str(alvo):
            raise DeviceError("o Android nao aceitou o novo brilho")
        return f"Brilho em {porcento}%"

    @ferramenta(MEXE)
    def volume(porcento: Porcento | None = None) -> str:
        """Portal: le o volume de videos e jogos, ou tenta mudar (0 a 100%). Em alguns Q-HEN so os botoes fisicos mudam."""
        atual, maximo = leitura.volume(portal.shell(guarda.VOLUME + "--get"))
        if porcento is None:
            return f"Volume em {round(atual * 100 / maximo)}%"
        if not 0 <= porcento <= 100:
            raise ValueError("use de 0 a 100")
        alvo = round(porcento * maximo / 100)
        portal.shell(f"{guarda.VOLUME}--set {alvo}")
        if not portal._esperar(lambda: leitura.volume(portal.shell(guarda.VOLUME + "--get"))[0] == alvo, 3):
            raise DeviceError("o Android aceitou o pedido mas nao mudou o volume; peca ao dono para usar os botoes do Portal")
        return f"Volume em {round(alvo * 100 / maximo)}% (antes: {round(atual * 100 / maximo)}%)"

    @ferramenta(LE)
    def testar_rede(ip: str | None = None, demorado: bool = False) -> str:
        """Portal: mede o atraso ate o roteador, ate o PS5 (ip="ps5", o PC acha o endereco sozinho) ou ate um IP da casa, e avisa se
        passa pelo Tailscale.

        demorado: mede por 30 s e conta os engasgos. Use quando a imagem trava so de vez em quando.
        Use antes de culpar o streaming. So aceita IP da rede local ou do Tailscale; nao fala com a internet.
        """
        if ip is None:
            m = re.search(r"^default via (\d+\.\d+\.\d+\.\d+) dev wlan\d", portal.shell(guarda.ROTEADOR), re.M)
            if not m:
                raise DeviceError("nao achei o roteador; o Portal esta no Wi-Fi?")
            ip, nome = m[1], "roteador"
        elif ip.strip().casefold() == "ps5":
            ip, nome = ps5.endereco(), "PS5"
            if not ip:
                raise DeviceError("nenhum PS5 respondeu na rede do PC; confira com ps5_na_rede ou passe o IP dele")
        else:
            nome = "IP informado"
        ip = guarda.da_casa(ip)
        vezes = 150 if demorado else 10
        rota = portal.shell(f"ip route get {ip}")
        try:
            saida = portal.shell(f"ping -c {vezes} -i 0.2 -W 1 {ip}")
            r = leitura.ping(saida)
        except DeviceError as erro:  # o ping sai com erro quando ninguem responde; queda da conexao e outra coisa
            if portal.serial is None or "timed out" in str(erro):
                raise
            r = {"perda": 100.0}
        linhas = []
        if "media" in r:
            linhas.append(f"Ate o {nome}: media {r['media']:.0f} ms, pior {r['maximo']:.0f} ms, variacao {r['variacao']:.0f} ms, perda {r['perda']:.0f}%")
            ruim = r["perda"] > 0 or r["media"] > 20 or r["variacao"] > 15
            if demorado:
                quantos, maior = leitura.engasgos(saida, vezes)
                linhas.append(
                    f"Em 30 s, {quantos} de {vezes} leituras atrasaram ou se perderam; o maior trecho ruim durou {maior:.1f} s."
                    if quantos
                    else "Em 30 s, nenhum engasgo."
                )
                ruim = r["media"] > 20 or quantos > 3  # em 150 leituras, um pico sozinho nao reprova
            linhas.append("Streaming pode engasgar." if ruim else "Bom para streaming.")
            if demorado and ruim:
                linhas.append("Repita perto do roteador e sem outros aparelhos baixando. Se melhorar, o problema e o Wi-Fi.")
            if demorado and (dica := leitura.conselho_wifi(leitura.wifi(portal.shell("cmd wifi status")))):
                linhas.append(dica)
        else:
            linhas.append(f"O {nome} nao respondeu. Alguns aparelhos ignoram este teste.")
        if re.search(r" dev tun\d+ ", rota):
            linhas.append(
                "Este caminho passa pelo Tailscale. Se engasgar em casa, compare com tailscale(ligado=false)."
            )
        return "\n".join(linhas)

    @ferramenta(LE)
    def pronto_para_jogar(fora_de_casa: bool = False) -> str:
        """Portal: uma checagem so antes de jogar: controles, bateria, calor, Wi-Fi, espaco, tempo de tela e rede. So le, nao muda nada.

        fora_de_casa: confere tambem o que o PC enxerga para jogar longe de casa (app de Remote Play e Tailscale) e lista o resto."""
        partes = [t.strip() for t in portal.shell(guarda.ESTADO).split(guarda.SEPARADOR)]
        if len(partes) != len(guarda.CONSULTAS):
            raise DeviceError("Resposta de estado incompleta.")
        bat, term, disco, rede, _, _, usb, _ = partes

        def controles() -> str:
            if usb not in ("0", "1"):
                raise ValueError("modo do USB Hub")
            return "controles parados; o dono toca em USB Hub ate DualSense" if usb == "1" else ""

        def bateria() -> str:
            b = leitura.bateria(bat)
            fraca = int(b["nivel"]) < 20 and b["situacao"] not in ("carregando", "cheia")
            return f"bateria em {b['nivel']}%, sem carregar" if fraca else ""

        def calor() -> str:
            t = leitura.temperaturas(term)
            if not t:
                raise ValueError("temperatura")
            return f"quente: {max(t.values())} C" if max(t.values()) >= 80 else ""

        def espaco() -> str:
            livre = leitura.espaco(disco)["livre_gb"]
            return f"so {livre} GB livres" if livre < 1 else ""

        def wifi() -> str:
            w = leitura.wifi(rede)
            if not w:
                return "sem Wi-Fi"
            if w["sinal_dbm"] < -70:
                return f"Wi-Fi fraco ({w['sinal_dbm']} dBm)"
            return "" if w["faixa"].startswith("5") else f"Wi-Fi em {w['faixa']}; 5 GHz e melhor para streaming"

        def tela() -> str:
            minutos = int(portal.shell("settings get system screen_off_timeout").strip()) // 60000
            return f"a tela apaga em {minutos} min" if minutos < 5 else ""

        def caminho() -> str:
            r = testar_rede()
            return "" if "Bom para streaming" in r else r.replace("\n", " ")

        avisos, falhas, onde = [], [], set()
        for nome, ver in [
            ("controles", controles),
            ("bateria", bateria),
            ("temperatura", calor),
            ("espaco", espaco),
            ("Wi-Fi", wifi),
            ("tempo de tela", tela),
            ("rede", caminho),
        ]:
            try:
                if aviso := ver():
                    avisos.append(aviso)
                    onde.add("rede" if nome in ("Wi-Fi", "rede") else "aparelho")
            except (ValueError, DeviceError, ToolError) as erro:
                # Pausa do dono e queda da conexao param tudo; testar_rede chega embrulhado em ToolError.
                if portal.serial is None or isinstance(erro, guarda.Bloqueado) or isinstance(erro.__cause__, guarda.Bloqueado):
                    raise
                falhas.append(nome)
        longe = []
        if fora_de_casa:
            try:
                menu = portal.menu()
                achado = next((p for p in sorted(menu) if any(n in p.casefold() for n in _REMOTE_PLAY)), None)
                if not achado:
                    avisos.append("nenhum app de Remote Play (o Chiaki e um deles)")
                if "com.tailscale.ipn" not in menu:
                    avisos.append("Tailscale nao instalado")
                elif not portal.ip_tailscale():
                    avisos.append("Tailscale desligado; ligue com tailscale(ligado=true)")
                longe = [
                    "O PC nao confere, pergunte ao dono:",
                    "- no PS5: Remote Play ligado e, no repouso, conectado a internet e ligando pela rede",
                    "- um aparelho ligado em casa dividindo a rede no Tailscale (subnet router)",
                    "- PS5 cadastrado no app pelo IP de casa",
                    "Teste antes de sair: Portal na internet do celular e abra o jogo.",
                ]
            except (ValueError, DeviceError) as erro:
                if portal.serial is None or isinstance(erro, guarda.Bloqueado):
                    raise
                falhas.append("fora de casa")
        linhas = ["Ver antes de jogar:", *(f"- {a}" for a in avisos)] if avisos else []
        if len(onde) == 1 and not falhas:
            linhas.append(f"Se a imagem engasgar, a causa mais provavel e {'a rede' if onde == {'rede'} else 'o aparelho'}.")
        if falhas:
            linhas.append(f"Nao consegui conferir: {', '.join(falhas)}.")
        return "\n".join([*(linhas or ["Pronto para jogar"]), *longe])

    @ferramenta(LE)
    def testar_cabo(segundos: Annotated[int, Field(ge=5, le=60)] = 20) -> str:
        """Portal: acompanha a carga por 5 a 60 s e conta quantas vezes o carregador caiu. Para cabo ou carregador ruim: peca ao dono
        para mexer no cabo durante o teste. Para testar o carregador da tomada, conecte antes por Wi-Fi."""
        if not 5 <= segundos <= 60:
            raise ValueError("Escolha de 5 a 60 segundos.")
        pelo_cabo = portal.conexao() == "cabo"
        fim = time.monotonic() + segundos
        leituras = []
        try:
            while True:
                leituras.append(leitura.carga(portal.shell("dumpsys battery")))
                if time.monotonic() >= fim:
                    break
                time.sleep(1)
        except DeviceError as erro:
            if pelo_cabo and portal.serial is None:
                raise DeviceError("o cabo do PC caiu durante o teste. Conecte por Wi-Fi com reconectar(via='wifi') e repita.") from erro
            raise
        texto = leitura.relatorio_carga(leituras)
        return texto + ("\nO PC esta no cabo: isto mede o cabo do PC, nao o carregador da tomada." if pelo_cabo else "")

    @ferramenta(LE)
    def erros_recentes() -> str:
        """Portal: apps que fecharam com erro desde que ele ligou. Mostra hora, app e tipo, sem o conteudo da mensagem."""
        achados = leitura.erros(portal.shell(guarda.ERROS))
        if not achados:
            return "Nenhum app fechou com erro"
        conta: dict[tuple[str, str], list[str]] = {}
        for hora, app, tipo in achados:
            conta.setdefault((app, tipo), []).append(hora)
        return "\n".join(f"{NOMES.get(a, a)}: {t}, {len(h)}x, ultimo em {h[-1]}" for (a, t), h in conta.items())

    @ferramenta(LE)
    def por_que_fechou(app: str) -> str:
        """Portal: as ultimas vezes que um app fechou e o motivo: falta de memoria, travamento, erro ou fechado pelo dono."""
        pacote = portal.resolver(app, portal.instalados())
        achados = leitura.saidas(portal.shell(guarda.SAIDAS_DO_APP + pacote))[:8]
        if not achados:
            return f"O Android nao guardou nenhum fechamento de {NOMES.get(pacote, pacote)}"
        return "\n".join(f"{hora}: {motivo}" + (f", usando {mb} MB" if mb else "") for hora, motivo, mb in achados)

    @ferramenta(MEXE)
    def midia(acao: Literal["pausar", "continuar", "proximo", "anterior", "voltar", "avancar"]) -> str:
        """Portal: pausa, continua ou pula o video ou a musica que esta tocando, sem ler a tela. Use quando snapshot falhar por causa
        do video em movimento. Nem todo app obedece: confira com screenshot."""
        portal.shell(guarda.MIDIA[acao])
        return f"Mandei {acao}. Confira com screenshot se o app obedeceu."

    @ferramenta(SERIO)
    def arrastar(
        x1: int, y1: int, x2: int, y2: int, app_esperado: str, ms: Annotated[int, Field(ge=100, le=5000)] = 800
    ) -> str:
        """Portal: arrasta o dedo de um ponto a outro, nos pixels do screenshot. Para barra de video, mapa ou controle deslizante."""
        pontos = [round(n / SCREENSHOT_SCALE) for n in (x1, y1, x2, y2)]
        if min(pontos) < 0 or max(pontos[::2]) >= 1920 or max(pontos[1::2]) >= 1080:
            raise ValueError("ponto fora da tela: use os pixels do screenshot, ate 1151 x 647")
        with portal.alvo(app_esperado):
            portal.swipe(*pontos, ms)
        return f"Arrastei de ({x1}, {y1}) ate ({x2}, {y2})"

    @ferramenta(MEXE)
    def gravar_tela(segundos: Annotated[int, Field(ge=2, le=30)] = 8) -> str:
        """Portal: grava a tela por 2 a 30 s e guarda o MP4 no PC, sem som. Para ver engasgo ou movimento, que a foto nao mostra.

        Video protegido (streaming pago) sai preto. Mostra tudo que estiver na tela: avise o dono antes.
        """
        video = portal.gravar(segundos)
        return f"Gravado em {video} ({max(video.stat().st_size // 1024, 1)} KB)"

    @ferramenta(LE)
    def bluetooth() -> str:
        """Portal: se o Bluetooth esta ligado, o que esta conectado e o codec do fone. Nao mostra endereco dos aparelhos."""
        ligado, conectados, codec = leitura.bluetooth(portal.shell(guarda.BLUETOOTH))
        if not ligado:
            return "Bluetooth desligado"
        linhas = ["Bluetooth ligado", "Conectado: " + (", ".join(conectados) or "nada")]
        if conectados and codec:
            linhas.append(f"Codec do fone: {codec}")
        return "\n".join(linhas)

    @ferramenta(MEXE)
    def sequencia(passos: list[Passo], app_esperado: str) -> str:
        """Jogo: 2 a 6 botoes em ordem num so envio, sem demora entre eles (menus, combos). Ate 4 s no total.

        passos: [{"botoes": ["DOWN"], "ms": 80, "espera": 120}, {"botoes": ["A"]}]. ms e espera sao opcionais.
        So em app baixado, com o pacote exato em app_esperado. Confira a tela depois.
        """
        lidos = []
        for p in passos:
            if not isinstance(p.get("botoes"), list) or set(p) - {"botoes", "ms", "espera"}:
                raise ValueError("cada passo leva 'botoes' e, se quiser, 'ms' e 'espera'")
            lidos.append((p["botoes"], p.get("ms", 100), p.get("espera", 120)))
        with portal.alvo(app_esperado):
            saida = portal.shell(guarda.sequencia(lidos))
        if saida.strip():
            raise DeviceError("O Android nao confirmou a sequencia. Confira a tela antes de repetir.")
        return "Enviado: " + ", ".join("+".join(b) for b, _, _ in lidos)

    @ferramenta(SERIO)
    def ligar_depuracao_wifi() -> str:
        """Portal: liga a 'Depuracao por Wi-Fi' usando o cabo, para depois trabalhar sem ele. Precisa do sim do dono e da janela do Windows."""
        ligada = portal.shell("settings get global adb_wifi_enabled").strip() == "1"
        if not ligada:
            portal.shell("settings put global adb_wifi_enabled 1")
        if not portal._esperar(lambda: bool(portal.enderecos_wifi()), 12):
            raise DeviceError("o Portal nao se anunciou no Wi-Fi; pode haver uma pergunta na tela dele para aceitar")
        return f"Depuracao por Wi-Fi ligada. Conectado por {portal.usar('wifi')}"

    @ferramenta(SERIO)
    def reiniciar() -> str:
        """Portal: reinicia normal. Precisa do sim do dono e da janela do Windows. O USB Hub volta para DualSense."""
        portal._adb("reboot")
        portal.serial = None
        return "Reiniciando. Em 1 a 2 minutos peca ao dono para tocar em USB Hub ate USB-C, ou ligar a Depuracao por Wi-Fi."

    @ferramenta(MEXE)
    def controle(botoes: list[Botao], duracao_ms: Annotated[int, Field(ge=20, le=2000)] = 120, app_esperado: str | None = None) -> str:
        """Segura 1 a 4 botões simultâneos por 20 a 2000 ms. Ex.: ["L1","A"], ["UP","RIGHT"].
        A, B, X, Y, L1, L2, R1, R2, START, SELECT, THUMBL, THUMBR, UP, DOWN, LEFT, RIGHT.
        app_esperado: nome exato do pacote Android. Informe sempre em jogos: app baixado dispensa a leitura da tela e fica
        bem mais rápido.
        A resposta confirma o envio pelo Android. Alguns jogos exigem um controle físico."""
        with portal.alvo(app_esperado):
            saida = portal.shell(guarda.controle(botoes, duracao_ms))
        if saida.strip():
            raise DeviceError("O Android não confirmou o comando de controle. Confira a tela antes de repetir.")
        return f"Enviado: {' + '.join(botoes)} por {duracao_ms} ms"

    @ferramenta(MEXE)
    def analogico(
        x: Annotated[int, Field(ge=-100, le=100)],
        y: Annotated[int, Field(ge=-100, le=100)],
        duracao_ms: Annotated[int, Field(ge=40, le=1500)] = 250,
        botoes: list[Botao] | None = None,
        app_esperado: str | None = None,
    ) -> str:
        """Move o analógico esquerdo experimental por 40 a 1500 ms e volta ao centro.
        Eixos de -100 a 100. Direita = X positivo, cima = Y negativo. (0,0) centraliza.
        app_esperado: nome exato do pacote Android. Informe sempre em jogos, fica bem mais rápido.
        Botões opcionais durante o movimento. O intervalo total inclui latência extra do Android.
        Teste no treino antes: alguns apps só aceitam controles físicos."""
        with portal.alvo(app_esperado):
            resposta = portal.shell(guarda.analogico(x, y, duracao_ms, botoes))
        if resposta.strip():
            raise DeviceError("Movimento não confirmado. Verifique a posição no app antes de continuar.")
        if not (x or y):
            return "Centro enviado"
        grupo = " + ".join(botoes or [])
        return f"X {x}%, Y {y}% {grupo}. Duração solicitada: {duracao_ms} ms. Centro enviado."

    @ferramenta(MEXE)
    def treino() -> str:
        """Abre o teste de acentos e botões no painel 0.2.0. Toma a tela do Portal."""
        resposta = portal.shell(f"am start -n {guarda.TREINO}")
        if "Error" in resposta or "Exception" in resposta:
            raise DeviceError("Não abriu o treino. Confira se o APK 0.2.0 está instalado.")
        return "Treino solicitado. Confira com snapshot antes de enviar texto ou botões."

    return mcp


def _usb(usb: str) -> str:
    if usb not in {"0", "1"}:
        return "não informado"
    if usb == "1":
        return "USB-C (cabo funciona; controles e luz parados)"
    return "DualSense (controles e luz funcionam; cabo nao aparece no PC)"
