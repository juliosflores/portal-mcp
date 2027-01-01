"""Pergunta na rede de casa se o PS5 esta ligado ou em repouso. So pergunta: nao acorda, nao pareia, nao controla.

E o mesmo "quem esta ai?" que os apps de Remote Play mandam (porta 9302, ver o projeto Chiaki). Sai do PC, nao do Portal.
"""

import contextlib
import select
import socket
import time

from . import guarda

PORTA = 9302
PERGUNTA = b"SRCH * HTTP/1.1\ndevice-discovery-protocol-version:00030010\n"
SITUACAO = {"200": "ligado", "620": "em repouso"}


def ler(resposta: bytes) -> str | None:
    """Situacao do PS5, ou None se nao for a resposta de um. O nome e o identificador do aparelho ficam de fora."""
    linhas = resposta.decode(errors="replace").splitlines()
    partes = linhas[0].split() if linhas else []
    campos = {c.strip().lower(): v.strip() for c, _, v in (linha.partition(":") for linha in linhas[1:])}
    if len(partes) < 2 or not partes[0].startswith("HTTP/") or campos.get("host-type") != "PS5":
        return None
    return SITUACAO.get(partes[1])


def meus_enderecos() -> list[str]:
    achados = []
    for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
        with contextlib.suppress(guarda.Bloqueado):
            if not guarda.do_tailscale(ip):
                achados.append(guarda.da_casa(ip))
    return achados


def procurar(segundos: float = 3) -> list[str]:
    """A situacao de cada PS5 que respondeu."""
    return list(_perguntar(segundos).values())


def endereco(segundos: float = 3) -> str | None:
    """IP do primeiro PS5 que respondeu, para o teste de rede. Nao vai para a conversa."""
    return next(iter(_perguntar(segundos)), None)


def _perguntar(segundos: float) -> dict[str, str]:
    saidas, achados = [], {}
    try:
        for ip in meus_enderecos():
            with contextlib.suppress(OSError):  # uma placa de rede desligada nao impede as outras
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                saidas.append(s)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                s.setblocking(False)
                s.bind((ip, 0))
        fim, proxima = time.monotonic() + segundos, 0.0
        while saidas and (agora := time.monotonic()) < fim:
            if agora >= proxima:  # UDP se perde: pergunta de novo a cada segundo
                proxima = agora + 1
                for s in saidas:
                    with contextlib.suppress(OSError):
                        s.sendto(PERGUNTA, ("255.255.255.255", PORTA))
            for s in select.select(saidas, [], [], 0.2)[0]:
                with contextlib.suppress(OSError, guarda.Bloqueado):
                    dados, (ip, _) = s.recvfrom(2048)
                    if situacao := ler(dados):
                        achados[guarda.da_casa(ip)] = situacao
    finally:
        for s in saidas:
            s.close()
    return achados
