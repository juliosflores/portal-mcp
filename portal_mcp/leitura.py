"""Transforma o texto do Android em dados. Sem aparelho, sem rede: so texto."""

import re
from dataclasses import dataclass

_NUM = r"(-?\d+(?:\.\d+)?)"
_RET = rf"\[{_NUM},? {_NUM},? {_NUM},? {_NUM}\]"
_CAMADA = re.compile(r"^\s*- Output Layer 0x[0-9a-f]+\((?P<nome>.*)\)\s*$", re.M)
_CARGA = {"1": "desconhecido", "2": "carregando", "3": "gastando bateria", "4": "ligado, sem carregar", "5": "cheia"}

_SAUDE = {"2": "boa", "3": "quente demais", "4": "no fim", "5": "tensao alta demais", "6": "com defeito", "7": "fria demais"}
# Numeros do Android (ApplicationExitInfo). O texto livre "description" nao e mostrado: pode trazer dado do app.
_SAIDA = {
    "1": "fechou sozinho", "2": "encerrado pelo sistema", "3": "faltou memoria", "4": "erro no app", "5": "erro no app (codigo nativo)",
    "6": "travou e parou de responder", "7": "nao conseguiu abrir", "8": "uma permissao mudou", "9": "gastou recursos demais",
    "10": "fechado pelo dono", "11": "o usuario saiu", "12": "outro app de que ele dependia fechou", "13": "fechado pelo sistema",
    "14": "congelado pelo sistema", "15": "o app foi alterado", "16": "o app foi atualizado",
}  # fmt: skip


def saidas(texto: str) -> list[tuple[str, str, int | None]]:
    """(hora, motivo, memoria em MB) das ultimas vezes que o app fechou, da mais nova para a mais velha."""
    achados = []
    for bloco in texto.split("ApplicationExitInfo #")[1:]:
        hora = re.search(r"\btimestamp=(\d{4}-\d\d-\d\d \d\d:\d\d)", bloco)
        motivo = re.search(r"\breason=(\d+)", bloco)
        if hora and motivo:
            mb = re.search(r"\brss=([\d.]+)([KMG]B)", bloco)
            memoria = round(float(mb[1]) * {"KB": 1 / 1024, "MB": 1, "GB": 1024}[mb[2]]) if mb else None
            achados.append((hora[1], _SAIDA.get(motivo[1], "motivo desconhecido"), memoria or None))
    return sorted(achados, key=lambda a: a[0], reverse=True)


def bateria(texto: str) -> dict:
    campo = dict(re.findall(r"^\s*([A-Za-z ]+): (\S+)\s*$", texto, re.M))
    if "level" not in campo:
        raise ValueError("o Portal nao informou a bateria")
    return {
        "nivel": int(campo["level"]),
        "situacao": _CARGA.get(campo.get("status", ""), "desconhecido"),
        "temperatura": int(campo["temperature"]) / 10 if "temperature" in campo else None,
        "saude": _SAUDE.get(campo.get("health", "")),
        "cabo": campo.get("USB powered") == "true" or campo.get("AC powered") == "true",
    }


def carga(texto: str) -> dict:
    """O que o carregamento mostra agora: de onde vem a energia, nivel, calor, tensao e o maximo que o carregador oferece."""
    campo = dict(re.findall(r"^\s*([A-Za-z ]+): (\S+)\s*$", texto, re.M))
    if "level" not in campo:
        raise ValueError("o Portal nao informou a bateria")
    numero = {k: int(v) for k, v in campo.items() if v.isdigit()}
    nomes = {"AC powered": "tomada", "USB powered": "USB", "Wireless powered": "sem fio", "Dock powered": "base"}
    return {
        "fonte": next((n for k, n in nomes.items() if campo.get(k) == "true"), None),
        "nivel": numero["level"],
        "temperatura": numero["temperature"] / 10 if "temperature" in numero else None,
        "tensao_v": numero["voltage"] / 1000 if numero.get("voltage") else None,
        "maximo_w": numero.get("Max charging current", 0) * numero.get("Max charging voltage", 0) / 1e12 or None,
    }


def relatorio_carga(leituras: list[dict]) -> str:
    primeira, ultima = leituras[0], leituras[-1]
    ligadas = [x for x in leituras if x["fonte"]]
    quedas = sum(bool(a["fonte"]) and not b["fonte"] for a, b in zip(leituras[:-1], leituras[1:], strict=True))
    if not ligadas:
        linhas = ["Carregador desligado durante todo o teste."]
    else:
        linhas = [f"Carregando por {ligadas[-1]['fonte']}. " + (f"O carregador caiu {quedas}x." if quedas else "O carregador nao caiu.")]
    linhas.append(f"Bateria: {primeira['nivel']}% no inicio, {ultima['nivel']}% no fim.")
    if calor := [x["temperatura"] for x in leituras if x["temperatura"] is not None]:
        linhas.append(f"Temperatura da bateria: ate {max(calor)} C.")
    if tensao := [x["tensao_v"] for x in leituras if x["tensao_v"]]:
        linhas.append(f"Tensao: {min(tensao):.2f} a {max(tensao):.2f} V.")
    if maximo := [x["maximo_w"] for x in ligadas if x["maximo_w"]]:
        linhas.append(f"Maximo que o Android diz que o carregador oferece: {min(maximo):.1f} a {max(maximo):.1f} W.")
    linhas.append(f"{len(leituras)} leituras, uma por segundo: queda mais curta que isso pode passar.")
    return "\n".join(linhas)


def tamanhos(texto: str, pasta: str) -> list[str]:
    """Saida do du: subpastas da maior para a menor; o total da pasta vem primeiro."""
    achados = [(int(m[1]), m[2]) for m in re.finditer(r"^(\d+)\t(.+)$", texto, re.M)]

    def mostrar(kb: int) -> str:
        return f"{kb / 1048576:.1f} GB" if kb >= 1048576 else f"{kb / 1024:.1f} MB" if kb >= 1024 else f"{kb} KB"

    total = [f"Total: {mostrar(kb)} (arquivos soltos entram aqui)" for kb, caminho in achados if caminho == pasta]
    resto = sorted((a for a in achados if a[1] != pasta), reverse=True)
    return total + [f"{caminho.rsplit('/', 1)[-1]}/  {mostrar(kb)}" for kb, caminho in resto]


def temperaturas(texto: str) -> dict[str, float]:
    """A mais quente de cada grupo, de preferencia a leitura atual (e nao a guardada)."""
    atual = texto.partition("Current temperatures from HAL:")[2] or texto
    saida: dict[str, float] = {}
    for valor, nome in re.findall(r"Temperature\{mValue=([-\d.]+), mType=\d+, mName=([^,]+),", atual):
        grupo = {"battery": "bateria", "skin": "carcaca", "GPU": "GPU"}.get(
            nome, "CPU" if nome.startswith("CPU") else None
        )
        if grupo and float(valor) > 0:
            saida[grupo] = max(saida.get(grupo, 0.0), round(float(valor), 1))
    return saida


def espaco(texto: str) -> dict[str, float]:
    campos = (texto.strip().splitlines() or [""])[-1].split()
    if len(campos) < 6 or not campos[1].isdigit() or not campos[3].isdigit():
        raise ValueError("o Portal nao informou o espaco")
    total, livre = int(campos[1]), int(campos[3])
    return {"total_gb": round(total / 1048576, 1), "livre_gb": round(livre / 1048576, 1)}


def extra(texto: str) -> dict[str, float] | None:
    """A particao opcional do Q-HEN. None quando /sdcard/Extra e so uma pasta ou nao existe."""
    linha = (texto.strip().splitlines() or [""])[-1].split()
    return espaco(texto) if linha and linha[-1].endswith("/Extra") else None


def wifi(texto: str) -> dict | None:
    """None quando nao esta conectado."""
    rede = re.search(r'Wifi is connected to "(.*)"', texto)
    if not rede:
        return None

    def pega(padrao: str) -> str | None:
        achado = re.search(padrao, texto)
        return achado[1] if achado else None

    mhz = int(pega(r"Frequency: (\d+)MHz") or 0)
    return {
        "rede": rede[1],
        "ip": pega(r"IP: /([\d.]+)"),
        "sinal_dbm": int(pega(r"RSSI: (-?\d+)") or 0),
        "velocidade_mbps": int(pega(r"Link speed: (\d+)Mbps") or 0),
        "faixa": "5 GHz" if mhz > 4000 else "2,4 GHz",
        "canal": (mhz - 5000) // 5 if 5000 < mhz < 5900 else (mhz - 2407) // 5 if 2400 < mhz < 2480 else None,
    }


def conselho_wifi(w: dict | None) -> str | None:
    """O que trocar no roteador. Nos canais de 52 a 144 ele e obrigado a sair se ouvir um radar."""
    if not w or not w.get("canal"):
        return None
    if w["faixa"].startswith("2"):
        return f"Wi-Fi em 2,4 GHz (canal {w['canal']}): passe o Portal para 5 GHz."
    if 52 <= w["canal"] <= 144:
        return f"Wi-Fi no canal {w['canal']}, que o roteador pode largar sozinho. Experimente 36 a 48, ou 149 em diante."
    return None


def app_na_frente(texto: str) -> str | None:
    achado = re.search(r"mCurrentFocus=Window\{\S+ \S+ ([^/}\s]+)", texto)
    return achado[1] if achado else None


def apps_do_menu(texto: str) -> dict[str, str]:
    """pacote -> tela inicial."""
    return {p: f"{p}/{tela}" for p, tela in re.findall(r"^\s+([A-Za-z][\w.]+)/([\w.$]+)\s*$", texto, re.M)}


def pacotes(texto: str) -> set[str]:
    return set(re.findall(r"^package:(\S+)$", texto, re.M))


@dataclass(frozen=True)
class Video:
    camada: str
    largura: int
    altura: int
    tela_largura: int
    tela_altura: int

    def __str__(self) -> str:
        return f"{self.largura}x{self.altura} (ocupa {self.tela_largura}x{self.tela_altura} da tela)"


def videos(texto: str) -> list[Video]:
    """Mede o recorte da camada na composição. Pode haver escala anterior pelo app.

    sourceCrop e o pedaco do quadro que o app entregou; displayFrame e o espaco que
    ele ocupa no painel. O painel do Portal e 1080x1920 em pe, entao displayFrame vem deitado: com giro de 90
    graus (bit 4 de bufferTransform) largura e altura trocam.
    """
    inicios = list(_CAMADA.finditer(texto))
    saida = []
    for i, inicio in enumerate(inicios):
        fim = inicios[i + 1].start() if i + 1 < len(inicios) else len(texto)
        bloco = texto[inicio.end() : fim]
        nome = inicio["nome"]
        if "SurfaceView[" not in nome or "Background for" in nome:
            continue
        quadro = re.search(rf"displayFrame={_RET}\s+sourceCrop={_RET}\s+bufferTransform=[^(]*\((\d+)\)", bloco)
        if not quadro:
            continue
        x1, y1, x2, y2, a1, b1, a2, b2 = (float(v) for v in quadro.groups()[:8])
        tela = (round(x2 - x1), round(y2 - y1))
        if int(quadro[9]) & 4:
            tela = tela[::-1]
        largura, altura = round(a2 - a1), round(b2 - b1)
        if min(largura, altura, *tela) > 0:
            saida.append(Video(nome, largura, altura, *tela))
    return saida


def relatorio_video(amostras: list[tuple[float, list[Video]]], app: str | None) -> str:
    """Não confunde janelas sobrepostas com mudança de resolução da reprodução."""
    linhas = []
    anterior = None
    tamanhos = []
    for tempo, camadas in amostras:
        candidatas = [c for c in camadas if app and f"SurfaceView[{app}/" in c.camada]
        if len(candidatas) == 1:
            v = candidatas[0]
            tamanhos.append((v.largura, v.altura))
            descricao = str(v)
            if v.tela_largura > v.largura and v.tela_altura > v.altura:
                descricao += " · ampliada"
        elif candidatas:
            descricao = f"{len(candidatas)} superfícies simultâneas: " + " / ".join(map(str, candidatas))
        else:
            descricao = "sem superfície identificável do app"
        if anterior != descricao:
            linhas.append(f"{tempo:.1f}s: {descricao}")
            anterior = descricao
    resumo = f"Leituras com uma superfície: {len(tamanhos)}/{len(amostras)}."
    if tamanhos:
        ordenados = sorted(tamanhos, key=lambda par: par[0] * par[1])
        resumo += f" Menor: {ordenados[0][0]}x{ordenados[0][1]}. Maior: {ordenados[-1][0]}x{ordenados[-1][1]}."
    else:
        resumo += " Não foi possível isolar a reprodução. Apps com TextureView podem ocultar a resolução."
    return "\n".join([resumo, *linhas, "Medida do recorte da camada, sem confirmar a resolução original do arquivo."])


def camada_de_quadros(texto: str, pacote: str, janela: bool = False) -> str:
    """Prefira uma SurfaceView única. Uma janela de app pode incluir menus e animações."""
    nomes = {m["nome"] for m in _CAMADA.finditer(texto)}
    superficies = {n for n in nomes if n.startswith(f"SurfaceView[{pacote}/")}
    candidatas = superficies if superficies and not janela else {n for n in nomes if n.startswith(pacote + "/")}
    if len(candidatas) != 1:
        raise ValueError("Não há uma camada única para medir. Tente janela=True ou volte à reprodução.")
    return candidatas.pop()


def tempos_apresentacao(texto: str) -> tuple[int, list[int]]:
    """Período de atualização e instantes reais de apresentação, em nanossegundos."""
    linhas = texto.strip().splitlines()
    if not linhas or not linhas[0].isdigit() or not 1_000_000 <= int(linhas[0]) <= 100_000_000:
        raise ValueError("O Android não informou um período de atualização válido.")
    instantes = []
    for linha in linhas[1:]:
        if not re.fullmatch(r"\s*-?[0-9]+\s+-?[0-9]+\s+-?[0-9]+\s*", linha):
            raise ValueError("Estatísticas de apresentação incompletas.")
        valor = int(linha.split()[1])
        if 0 < valor < 2**63 - 1:
            instantes.append(valor)
    if not instantes:
        raise ValueError("Sem tempos de apresentação válidos para essa camada.")
    return int(linhas[0]), sorted(set(instantes))


def relatorio_quadros(leituras: list[tuple[int, list[int]]], janela: bool, segundos: float) -> str:
    """Remove o histórico anterior e detecta perda de amostras do buffer circular."""
    primeira = leituras[0][1][-1]
    novos = []
    ultimo = primeira
    for _, tempos in leituras[1:]:
        if ultimo not in tempos:
            raise ValueError("O histórico de quadros foi interrompido ou sobrescrito. Não calculei a taxa.")
        novos.extend(t for t in tempos if t > ultimo)
        ultimo = tempos[-1]
    origem = "Janela do app, incluindo a interface" if janela else "SurfaceView do app"
    periodos = [v[0] for v in leituras]
    painel = f"{1e9 / periodos[-1]:.1f} Hz" if len(set(periodos)) == 1 else "frequência variável"
    linhas = [f"{origem}. Painel: {painel}.", f"{len(novos)} apresentações novas em {segundos:.2f} s de coleta."]
    if len(novos) >= 6 and novos[-1] - novos[0] >= 200_000_000:
        intervalos = sorted((b - a) / 1e6 for a, b in zip(novos[:-1], novos[1:], strict=True))
        p95 = intervalos[(len(intervalos) * 95 - 1) // 100]
        fps = (len(novos) - 1) * 1e9 / (novos[-1] - novos[0])
        linhas.append(f"Entre o primeiro e o último quadro novo: {fps:.1f} FPS.")
        linhas.append(f"Intervalo p95: {p95:.1f} ms. Maior intervalo: {intervalos[-1]:.1f} ms.")
    else:
        linhas.append("Poucos quadros novos para estimar FPS. A tela pode estar parada.")
    linhas.append("Mede apresentações da camada, sem identificar os FPS originais do jogo ou do arquivo.")
    return "\n".join(linhas)


def volume(texto: str) -> tuple[int, int]:
    """Nivel atual e maximo do volume de midia."""
    if not (m := re.search(r"volume is (\d+) in range \[\d+\.\.(\d+)\]", texto)) or int(m[2]) == 0:
        raise ValueError("volume nao informado")
    return int(m[1]), int(m[2])


def ping(texto: str) -> dict:
    perda = re.search(r"([\d.]+)% packet loss", texto)
    tempos = re.search(r"= ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+) ms", texto)
    if not perda:
        raise ValueError("teste de rede sem resposta")
    r = {"perda": float(perda[1])}
    if tempos:
        r |= dict(zip(("minimo", "media", "maximo", "variacao"), map(float, tempos.groups()), strict=True))
    return r


def engasgos(texto: str, enviados: int, limite: float = 50) -> tuple[int, float]:
    """Quantos pacotes atrasaram mais que o limite ou se perderam, e o maior trecho seguido assim, em segundos."""
    tempos: dict[int, float] = {}
    for n, ms in re.findall(r"icmp_seq=(\d+) .*?time=([\d.]+) ms", texto):
        tempos[int(n)] = min(float(ms), tempos.get(int(n), float(ms)))  # resposta repetida nao e atraso
    ruins = [tempos.get(n, limite + 1) > limite for n in range(1, enviados + 1)]
    maior = seguido = 0
    for ruim in ruins:
        seguido = seguido + 1 if ruim else 0
        maior = max(maior, seguido)
    return sum(ruins), maior * 0.2


def erros(texto: str) -> list[tuple[str, str, str]]:
    """Hora, app e tipo do erro. A mensagem fica de fora: pode trazer dado pessoal."""
    achados, app, hora = [], None, ""
    for linha in texto.splitlines():
        m = re.match(r"(\d\d-\d\d \d\d:\d\d):\S+\s+\d+\s+\d+ [A-Z] \S+\s*: (.*)", linha)
        if not m:
            continue
        corpo = m[2].strip()
        if p := re.match(r"Process: ([\w.:]+)", corpo) or re.search(r">>> ([\w./:-]+) <<<", corpo):
            hora, app = m[1], p[1]
        elif app and (t := re.match(r"(?:[a-z_]\w*\.)+([A-Z][\w$]*)|signal \d+ \((SIG\w+)\)", corpo)):
            achados.append((hora, app, t[1] or t[2]))
            app = None
    return achados


def bluetooth(texto: str) -> tuple[bool, list[str], str | None]:
    """dumpsys bluetooth_manager: (ligado, nomes conectados, codec em uso). Enderecos ficam de fora."""
    ligado = bool(re.search(r"^\s*enabled: true\s*$", texto, re.M))
    aparelho = r"^\s*(?:[0-9A-Fa-fX]{2}:){5}[0-9A-Fa-fX]{2}\s*(?:\[[^\]\n]*\]\s*){0,2}(.*)\(Connected\)\s*$"
    nomes = [n.strip() or "aparelho sem nome" for n in re.findall(aparelho, texto, re.M)]
    codec = re.search(r"mCodecConfig:\s*\{codecName:([^,}]+)", texto)
    return ligado, nomes, codec[1].strip() if codec else None


def pasta(texto: str) -> list[str]:
    """Nome, tamanho e data de cada item do ls. O que nao der para entender sai como veio, para nao esconder arquivo."""
    itens = []
    for linha in texto.splitlines():
        if not linha.strip() or re.fullmatch(r"total \d+", linha.strip()):
            continue
        m = re.match(r"([-dl])\S*\s+\d+\s+\S+\s+\S+\s+(\d+)\s+(\d{4}-\d\d-\d\d \d\d:\d\d) (.+)$", linha)
        if not m:
            itens.append(linha)
            continue
        n = int(m[2])
        tamanho = "pasta" if m[1] == "d" else f"{n / 1e6:.1f} MB" if n >= 1e6 else f"{n / 1e3:.0f} KB" if n >= 1000 else f"{n} B"
        itens.append(f"{m[4]}{'/' if m[1] == 'd' else ''}  ({tamanho}, {m[3]})")
    return itens
