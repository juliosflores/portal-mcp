"""Instala o Portal MCP no Windows e o app no Portal. Chamado pelo Instalar.cmd; pode rodar de novo sem estragar nada."""

import argparse
import asyncio
import ctypes
import hashlib
import io
import os
import re
import shutil
import socket
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

import configurar
from android_pilot.device import DeviceError
from portal_mcp.portal import RAIZ, achar_adb

# O app publicado. Trocar os tres juntos a cada versao nova.
APK_NOME = "Portal-MCP-1.0.0.apk"
APK_URL = f"https://github.com/juliosflores/portal-mcp/releases/download/v1.0.0/{APK_NOME}"
APK_SHA256 = "ff5453efeb06b3ca679d25e6a8ccf5a9383d1ca3b591ec0b5e28854c5b8f1422"
# Versao fixa, direto do Google: o hash so vale para ela.
ADB_URL = "https://dl.google.com/android/repository/platform-tools_r37.0.4-win.zip"
ADB_SHA256 = "03970b47fa3fa4115287c1ed1a47226bbee4d7af467abf42b31ddcdbac02722a"
ADB_TERMOS = "https://developer.android.com/studio/terms"
ADB_PROTOCOLO = 41
PORTUGUES = sys.platform == "win32" and ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x16
SKILL = RAIZ / ".claude" / "skills" / "usar-portal" / "SKILL.md"


def fala(portugues: str, ingles: str) -> str:
    """Portugues no Windows em portugues, ingles no resto."""
    return portugues if PORTUGUES else ingles


def perguntar(texto: str, sim: bool) -> bool:
    """`sim` vem do --sim. Sem ninguem no teclado, a resposta e nao."""
    if sim:
        print(fala(f"{texto} Sim (--sim).", f"{texto} Yes (--sim)."))
        return True
    try:
        return input(fala(f"{texto} [s/N] ", f"{texto} [y/N] ")).strip().casefold() in {"s", "sim", "y", "yes"}
    except EOFError:
        print(fala("Sem resposta. Pulei.", "No answer. Skipped."))
        return False


def baixar(url: str, sha256: str) -> bytes | None:
    """O arquivo, ou None com o motivo na tela. Diferente do publicado nao passa."""
    try:
        with urllib.request.urlopen(url, timeout=60) as resposta:
            dados = resposta.read(40_000_000)
    except OSError:
        print(
            fala(
                "[falta] Não consegui baixar. Confira a internet.", "[missing] Download failed. Check your connection."
            )
        )
        return None
    if hashlib.sha256(dados).hexdigest() != sha256:
        print(
            fala(
                "[falta] O arquivo baixado não confere com o publicado. Joguei fora.",
                "[missing] The downloaded file does not match the published one. I threw it away.",
            )
        )
        return None
    return dados


def outro_adb() -> bool:
    """Ja ha um servidor ADB de versao diferente? O nosso derrubaria o dele sem avisar."""
    try:
        with socket.create_connection(("127.0.0.1", 5037), timeout=0.5) as s:
            s.settimeout(2)
            s.sendall(b"000chost:version")
            return s.makefile("rb").read(12) != b"OKAY0004" + b"%04x" % ADB_PROTOCOLO
    except (ConnectionRefusedError, TimeoutError):
        return False  # ninguem na porta
    except OSError:
        return True


def adb_pronto() -> bool:
    return bool(achar_adb() or shutil.which("adb"))


def preparar_adb(sim: bool) -> bool:
    if outro_adb():
        print(
            fala(
                "[falta] Outro programa de Android está aberto com um ADB diferente. Feche-o e tente de novo.",
                "[missing] Another Android program is running a different ADB. Close it and try again.",
            )
        )
        return False
    if adb_pronto():
        print(fala("[ok] ADB encontrado.", "[ok] ADB found."))
        return True
    print(
        fala(
            f"Falta o ADB, a ferramenta do Google que conversa com o Portal (8 MB, dl.google.com). Termos: {ADB_TERMOS}",
            f"ADB is missing. It is the Google tool that talks to the Portal (8 MB, dl.google.com). Terms: {ADB_TERMOS}",
        )
    )
    if not perguntar(fala("Aceitar os termos e baixar?", "Accept the terms and download?"), sim):
        return False
    dados = baixar(ADB_URL, ADB_SHA256)
    if not dados:
        return False
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        z.extractall(RAIZ / "ferramentas")
    print(fala("[ok] ADB pronto, dentro desta pasta.", "[ok] ADB ready, inside this folder."))
    return True


def _desta_pasta(saida: str) -> bool:
    """Compara o arquivo, e nao o texto: a mesma pasta pode ter dois caminhos (atalho de pasta do Windows)."""
    m = re.search(r"^\s*Args:\s*(.+iniciar\.py)\s*$", saida, re.M)
    try:
        return bool(m) and os.path.samefile(m[1], RAIZ / "iniciar.py")
    except OSError:
        return False


def registrar(sim: bool) -> bool:
    """Registra o servidor no Claude Code do usuario e copia a skill."""
    claude = shutil.which("claude")
    if not claude:
        print(
            fala(
                "[falta] Claude Code não encontrado. Instale em https://claude.com/claude-code e rode de novo.",
                "[missing] Claude Code not found. Get it at https://claude.com/claude-code and run this again.",
            )
        )
        return False
    python, iniciar = Path(sys.executable).as_posix(), (RAIZ / "iniciar.py").as_posix()
    atual = subprocess.run(
        [claude, "mcp", "get", "portal"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if atual.returncode == 0 and _desta_pasta(atual.stdout):
        print(fala("[ok] O Claude já conhece este servidor.", "[ok] Claude already knows this server."))
    elif atual.returncode == 0:
        # Pode ser outra copia deste projeto, ou outro programa com o mesmo nome: quem decide e o dono.
        print(
            fala(
                "[falta] O Claude já tem um servidor chamado portal, em outra pasta. Não troquei.",
                "[missing] Claude already has a server named portal in another folder. I left it alone.",
            )
        )
        print(
            fala(
                "        Para usar esta pasta: claude mcp remove portal -s user   e rode o instalador de novo.",
                "        To use this folder: claude mcp remove portal -s user   then run the installer again.",
            )
        )
        return False
    else:
        feito = subprocess.run(
            [claude, "mcp", "add", "-s", "user", "portal", "--", python, iniciar], capture_output=True, check=False
        )
        if feito.returncode:
            print(
                fala(
                    "[falta] O Claude recusou o registro. Veja o comando manual no README.",
                    "[missing] Claude refused the registration. See the manual command in the README.",
                )
            )
            return False
        print(fala("[ok] Servidor registrado no Claude.", "[ok] Server registered in Claude."))
    return copiar_skill(sim)


def copiar_skill(sim: bool) -> bool:
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    destino = base / "skills" / "usar-portal" / "SKILL.md"
    novo = SKILL.read_bytes()
    if (
        destino.exists()
        and destino.read_bytes() != novo
        and not perguntar(
            fala(
                "A skill usar-portal já existe e é diferente. Trocar?",
                "The usar-portal skill already exists and is different. Replace it?",
            ),
            sim,
        )
    ):
        print(fala("[ok] Skill antiga mantida.", "[ok] Kept the old skill."))
        return True
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(novo)
    print(fala("[ok] Skill usar-portal pronta.", "[ok] usar-portal skill ready."))
    return True


def vincular() -> bool:
    if (RAIZ / "serie.txt").exists() or os.environ.get("PORTAL_SERIE"):
        print(fala("[ok] Portal já cadastrado.", "[ok] Portal already registered."))
        return True
    print(
        fala(
            "No Portal: ligue a depuração USB, conecte o cabo no PC e toque em 'USB Hub' até aparecer 'USB-C'.",
            "On the Portal: turn on USB debugging, plug the cable into the PC and tap 'USB Hub' until it says 'USB-C'.",
        )
    )
    print(
        fala(
            "Se o Portal perguntar, permita a depuração neste PC.", "If the Portal asks, allow debugging from this PC."
        )
    )
    while True:
        try:
            configurar.vincular(RAIZ / "serie.txt")
            return True
        except (ValueError, DeviceError, OSError) as erro:
            print(
                fala(f"[falta] {erro}", f"[missing] {erro}")
                if isinstance(erro, ValueError)
                else fala("[falta] O ADB não respondeu.", "[missing] ADB did not answer.")
            )
        if not perguntar(fala("Tentar de novo?", "Try again?"), False):
            return False


def achar_apk(sim: bool) -> Path | None:
    """O compilado aqui tem preferencia: ele pode ser mais novo que o publicado."""
    local = RAIZ / "painel" / "saida" / "Portal-MCP.apk"
    if local.is_file():
        return local
    apk = RAIZ / "recebidos" / APK_NOME
    if apk.is_file() and hashlib.sha256(apk.read_bytes()).hexdigest() == APK_SHA256:
        return apk
    print(
        fala(
            f"O app do Portal é {APK_NOME}, cerca de 1 MB, da página do projeto no GitHub.",
            f"The Portal app is {APK_NOME}, about 1 MB, from the project page on GitHub.",
        )
    )
    if not perguntar(fala("Baixar?", "Download it?"), sim):
        return None
    dados = baixar(APK_URL, APK_SHA256)
    if not dados:
        return None
    apk.parent.mkdir(exist_ok=True)
    apk.write_bytes(dados)
    return apk


async def _mandar(apk: Path) -> tuple[bool, str]:
    env = {k: os.environ[k] for k in ("PORTAL_SERIE", "ADB_PATH", "LOCALAPPDATA") if k in os.environ}
    servidor = stdio_client(StdioServerParameters(command=sys.executable, args=[str(RAIZ / "iniciar.py")], env=env))
    async with Client(servidor) as cliente:
        resposta = await cliente.call_tool("instalar_apk", {"arquivo_no_pc": str(apk)})
        return not resposta.is_error, resposta.content[0].text


def instalar_app(sim: bool) -> bool:
    apk = achar_apk(sim)
    if not apk:
        return False
    print(
        fala(
            "Vai abrir uma janela do Windows pedindo a confirmação. Só o dono do Portal deve responder, em até 60 segundos.",
            "A Windows dialog will ask for confirmation. Only the Portal owner should answer, within 60 seconds.",
        )
    )
    # Pelo MCP, e nao pelo adb direto: a trava e a janela continuam valendo.
    try:
        ok, texto = asyncio.run(_mandar(apk))
    except (OSError, ExceptionGroup):
        ok, texto = False, fala("o servidor não respondeu", "the server did not answer")
    print(
        fala("[ok] App instalado no Portal.", "[ok] App installed on the Portal.")
        if ok
        else fala(f"[falta] App não instalado: {texto}", f"[missing] App not installed: {texto}")
    )
    return ok


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parte = parser.add_mutually_exclusive_group()
    parte.add_argument("--so-windows", action="store_true", help="Só o PC: ADB, Claude e skill")
    parte.add_argument("--so-portal", action="store_true", help="Só o Portal: cadastro e app")
    parser.add_argument(
        "--sim", action="store_true", help="Aceita as perguntas do PC. A janela do Portal continua pedindo"
    )
    opcoes = parser.parse_args(argv)
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    tudo = adb = preparar_adb(opcoes.sim)
    if not opcoes.so_portal:
        print("\n== Windows")
        tudo = registrar(opcoes.sim) and tudo
    if not opcoes.so_windows:
        print("\n== Portal")
        tudo = adb and vincular() and instalar_app(opcoes.sim) and tudo
    print(
        fala(
            "\nPronto. Abra uma conversa nova no Claude e diga: mostra o estado do meu Portal.",
            "\nDone. Open a new Claude conversation and say: show me the state of my Portal.",
        )
        if tudo
        else fala(
            "\nFicou algo para trás: veja as linhas com [falta]. Pode rodar de novo.",
            "\nSomething is missing: see the lines with [missing]. You can run this again.",
        )
    )
    return 0 if tudo else 1


if __name__ == "__main__":
    sys.exit(main())
