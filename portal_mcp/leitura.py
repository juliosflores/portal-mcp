"""Transforma o texto do Android em dados. Sem aparelho, sem rede: so texto."""

import re
from dataclasses import dataclass

_NUM = r"(-?\d+(?:\.\d+)?)"
_RET = rf"\[{_NUM},? {_NUM},? {_NUM},? {_NUM}\]"
_CAMADA = re.compile(r"^\s*- Output Layer 0x[0-9a-f]+\((?P<nome>.*)\)\s*$", re.M)
_CARGA = {"1": "desconhecido", "2": "carregando", "3": "gastando bateria", "4": "ligado, sem carregar", "5": "cheia"}


def bateria(texto: str) -> dict:
    campo = dict(re.findall(r"^\s*([A-Za-z ]+): (\S+)\s*$", texto, re.M))
    if "level" not in campo:
        raise ValueError("o Portal nao informou a bateria")
    return {
        "nivel": int(campo["level"]),
        "situacao": _CARGA.get(campo.get("status", ""), "desconhecido"),
        "temperatura": int(campo["temperature"]) / 10 if "temperature" in campo else None,
        "cabo": campo.get("USB powered") == "true" or campo.get("AC powered") == "true",
    }


def temperaturas(texto: str) -> dict[str, float]:
    """A mais quente de cada grupo, de preferencia a leitura atual (e nao a guardada)."""
    atual = texto.partition("Current temperatures from HAL:")[2] or texto
    saida: dict[str, float] = {}
    for valor, nome in re.findall(r"Temperature\{mValue=([-\d.]+), mType=\d+, mName=([^,]+),", atual):
        grupo = {"battery": "bateria", "skin": "carcaca", "GPU": "GPU"}.get(nome, "CPU" if nome.startswith("CPU") else None)
        if grupo and float(valor) > 0:
            saida[grupo] = max(saida.get(grupo, 0.0), round(float(valor), 1))
    return saida


def espaco(texto: str) -> dict[str, float]:
    campos = texto.strip().splitlines()[-1].split()
    if len(campos) < 6 or not campos[1].isdigit():
        raise ValueError("o Portal nao informou o espaco")
    total, livre = int(campos[1]), int(campos[3])
    return {"total_gb": round(total / 1048576, 1), "livre_gb": round(livre / 1048576, 1)}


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
    }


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
    """As camadas de video que estao na tela, com o tamanho real do quadro decodificado.

    sourceCrop e o pedaco do quadro que o app entregou (o tamanho real do video); displayFrame e o espaco que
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
        quadro = re.search(rf"displayFrame={_RET} sourceCrop={_RET} bufferTransform=[^(]*\((\d+)\)", bloco)
        if not quadro:
            continue
        x1, y1, x2, y2, a1, b1, a2, b2 = (float(v) for v in quadro.groups()[:8])
        tela = (round(x2 - x1), round(y2 - y1))
        if int(quadro[9]) & 4:
            tela = tela[::-1]
        largura, altura = round(a2 - a1), round(b2 - b1)
        if largura > 0 and altura > 0:
            saida.append(Video(nome, largura, altura, *tela))
    return saida
