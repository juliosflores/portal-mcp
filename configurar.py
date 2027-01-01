"""Configuração local e conferência do servidor via stdio. Nenhuma entrada de tela."""

import argparse
import asyncio
import os
import re
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

from android_pilot.device import DeviceError
from portal_mcp import __version__
from portal_mcp.portal import RAIZ, Portal, achar_adb


class Falta(ValueError):
    """Motivo para mostrar a pessoa, nas duas linguas; quem mostra escolhe."""

    def __init__(self, portugues: str, ingles: str) -> None:
        super().__init__(portugues)
        self.ingles = ingles


def candidato_usb(lista: str) -> str:
    prontos = []
    for linha in lista.splitlines():
        campos = linha.split()
        if len(campos) < 3 or campos[1] != "device" or "model:PlayStation_Portal" not in campos[2:]:
            continue
        # Não vincule um endereço IP ou um serviço mDNS como se fosse a série física.
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{2,127}", campos[0]) and not campos[0].startswith("adb-"):
            prontos.append(campos[0])
    if len(prontos) != 1:
        raise Falta(
            "Conecte exatamente um Portal autorizado por USB-C e confira a depuração USB.",
            "Connect exactly one authorized Portal over USB-C and check USB debugging.",
        )
    return prontos[0]


def situacao_usb(lista: str) -> str:
    """O que falta para cadastrar: pronto, dois, permitir, offline, outro ou vazio. Nunca devolve a serie."""
    try:
        candidato_usb(lista)
        return "pronto"
    except ValueError:
        cabo = [
            c for c in map(str.split, lista.splitlines()) if len(c) > 1 and not re.match(r"adb-|[\d.]+:|List$|\*", c[0])
        ]
    estados = [c[1] for c in cabo]
    if sum(c[1] == "device" and "model:PlayStation_Portal" in c for c in cabo) > 1:
        return "dois"
    # Sem permissao o ADB nao diz o modelo: pode ser o Portal ou um celular.
    return next(
        (s for e, s in (("unauthorized", "permitir"), ("offline", "offline"), ("device", "outro")) if e in estados),
        "vazio",
    )


def vincular(destino: Path) -> None:
    if destino.exists() or os.environ.get("PORTAL_SERIE"):
        raise Falta(
            "Já existe um cadastro. Use o diagnóstico sem --vincular. Nada foi substituído.",
            "A Portal is already registered. Run the check without --vincular. Nothing was replaced.",
        )
    portal = Portal(achar_adb())
    serie = candidato_usb(portal._adb_geral("devices", "-l"))
    portal.serie = serie
    if not portal._e_o_portal(serie):
        raise Falta(
            "A identidade do Portal não foi confirmada. Nada foi gravado. Tire o cabo, ligue de novo e repita.",
            "The Portal's identity was not confirmed. Nothing was saved. Unplug the cable, plug it back in and try again.",
        )
    with destino.open("x", encoding="utf-8") as arquivo:
        arquivo.write(serie + "\n")
    print("Um Portal foi vinculado. Mantenha serie.txt privado.")


async def conferir(local: bool) -> None:
    # Apenas as variáveis do projeto, além do ambiente padrão do SDK.
    env = {k: os.environ[k] for k in ("PORTAL_SERIE", "ADB_PATH", "LOCALAPPDATA") if k in os.environ}
    servidor = stdio_client(StdioServerParameters(command=sys.executable, args=[str(RAIZ / "iniciar.py")], env=env))
    async with Client(servidor) as cliente:
        ferramentas = {t.name for t in (await cliente.list_tools()).tools}
        essenciais = {"diagnostico", "controle", "analogico", "treino", "snapshot", "tap", "estado"}
        if not essenciais <= ferramentas or "shell" in ferramentas:
            raise ValueError("A interface do servidor não corresponde à versão esperada.")
        print(f"Servidor {__version__} iniciado via stdio. {len(ferramentas)} ferramentas disponíveis.")
        if local:
            return
        resposta = await cliente.call_tool("diagnostico", {})
        if resposta.is_error:
            raise ValueError("Confira série, autorização USB, conexão e pausa no painel. A consulta foi recusada.")
        print(resposta.content[0].text)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--vincular", action="store_true", help="Cadastrar um Portal conectado por cabo, uma vez")
    grupo.add_argument("--local", action="store_true", help="Conferir só o servidor, sem consultar o ADB")
    opcoes = parser.parse_args()
    try:
        if opcoes.vincular:
            vincular(RAIZ / "serie.txt")
        asyncio.run(conferir(opcoes.local))
    except ValueError as erro:
        print(erro, file=sys.stderr)
        return 1
    except (OSError, DeviceError, ExceptionGroup):
        print("Falha na verificação. Confira o ambiente Python, o ADB e o cadastro do Portal.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
