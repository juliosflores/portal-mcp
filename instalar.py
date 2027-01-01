"""Instala o Portal MCP no Windows e o app no Portal. Chamado pelo Instalar.cmd; pode rodar de novo sem estragar nada."""

import argparse
import asyncio
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

import configurar
from android_pilot.device import DeviceError
from portal_mcp.portal import RAIZ, achar_adb

# O app publicado. Trocar os tres juntos a cada versao nova.
APK_NOME = "Portal-MCP-0.7.0.apk"
APK_URL = f"https://github.com/juliosflores/portal-mcp/releases/download/v0.8.0/{APK_NOME}"
APK_SHA256 = "ff5453efeb06b3ca679d25e6a8ccf5a9383d1ca3b591ec0b5e28854c5b8f1422"
ADB_WINGET = ("winget", "install", "--id", "Google.PlatformTools", "-e", "--source", "winget")
SKILL = RAIZ / ".claude" / "skills" / "usar-portal" / "SKILL.md"


def perguntar(texto: str, sim: bool) -> bool:
    """`sim` vem do --sim. Sem ninguem no teclado, a resposta e nao."""
    if sim:
        print(f"{texto} Sim (--sim).")
        return True
    try:
        return input(f"{texto} [s/N] ").strip().casefold() in {"s", "sim"}
    except EOFError:
        print("Sem resposta. Pulei.")
        return False


def preparar_adb(sim: bool) -> bool:
    if achar_adb() or shutil.which("adb"):
        print("[ok] ADB encontrado.")
        return True
    print("Falta o ADB, a ferramenta do Google que conversa com o Portal (Google.PlatformTools, pelo winget).")
    if not perguntar("Instalar o ADB?", sim):
        return False
    if subprocess.run(ADB_WINGET, check=False).returncode or not achar_adb():
        print("[falta] O ADB não ficou pronto. Rode de novo ou instale à mão: " + " ".join(ADB_WINGET))
        return False
    print("[ok] ADB instalado.")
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
        print("[falta] Claude Code não encontrado. Instale em https://claude.com/claude-code e rode de novo.")
        return False
    python, iniciar = Path(sys.executable).as_posix(), (RAIZ / "iniciar.py").as_posix()
    atual = subprocess.run([claude, "mcp", "get", "portal"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if atual.returncode == 0 and _desta_pasta(atual.stdout):
        print("[ok] O Claude já conhece este servidor.")
    elif atual.returncode == 0:
        # Pode ser outra copia deste projeto, ou outro programa com o mesmo nome: quem decide e o dono.
        print("[falta] O Claude já tem um servidor chamado portal, em outra pasta. Não troquei.")
        print("        Para usar esta pasta: claude mcp remove portal -s user   e rode o instalador de novo.")
        return False
    else:
        feito = subprocess.run([claude, "mcp", "add", "-s", "user", "portal", "--", python, iniciar], capture_output=True, check=False)
        if feito.returncode:
            print("[falta] O Claude recusou o registro. Veja o comando manual no README.")
            return False
        print("[ok] Servidor registrado no Claude.")
    return copiar_skill(sim)


def copiar_skill(sim: bool) -> bool:
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    destino = base / "skills" / "usar-portal" / "SKILL.md"
    novo = SKILL.read_bytes()
    if destino.exists() and destino.read_bytes() != novo and not perguntar("A skill usar-portal já existe e é diferente. Trocar?", sim):
        print("[ok] Skill antiga mantida.")
        return True
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(novo)
    print("[ok] Skill usar-portal pronta.")
    return True


def vincular() -> bool:
    if (RAIZ / "serie.txt").exists() or os.environ.get("PORTAL_SERIE"):
        print("[ok] Portal já cadastrado.")
        return True
    print("No Portal: ligue a depuração USB, conecte o cabo no PC e toque em 'USB Hub' até aparecer 'USB-C'.")
    print("Se o Portal perguntar, permita a depuração neste PC.")
    while True:
        try:
            configurar.vincular(RAIZ / "serie.txt")
            return True
        except (ValueError, DeviceError, OSError) as erro:
            print(f"[falta] {erro}" if isinstance(erro, ValueError) else "[falta] O ADB não respondeu.")
        if not perguntar("Tentar de novo?", False):
            return False


def achar_apk(sim: bool) -> Path | None:
    """O compilado aqui tem preferencia: ele pode ser mais novo que o publicado."""
    local = RAIZ / "painel" / "saida" / "Portal-MCP.apk"
    if local.is_file():
        return local
    apk = RAIZ / "recebidos" / APK_NOME
    if apk.is_file() and hashlib.sha256(apk.read_bytes()).hexdigest() == APK_SHA256:
        return apk
    print(f"O app do Portal é {APK_NOME}, cerca de 1 MB, da página do projeto no GitHub.")
    if not perguntar("Baixar?", sim):
        return None
    try:
        with urllib.request.urlopen(APK_URL, timeout=60) as resposta:
            dados = resposta.read(20_000_000)
    except OSError:
        print("[falta] Não consegui baixar. Confira a internet.")
        return None
    if hashlib.sha256(dados).hexdigest() != APK_SHA256:
        print("[falta] O arquivo baixado não confere com o publicado. Joguei fora.")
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
    print("Vai abrir uma janela do Windows pedindo a confirmação. Só o dono do Portal deve responder, em até 60 segundos.")
    # Pelo MCP, e nao pelo adb direto: a trava e a janela continuam valendo.
    try:
        ok, texto = asyncio.run(_mandar(apk))
    except (OSError, ExceptionGroup):
        ok, texto = False, "o servidor não respondeu"
    print("[ok] App instalado no Portal." if ok else f"[falta] App não instalado: {texto}")
    return ok


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parte = parser.add_mutually_exclusive_group()
    parte.add_argument("--so-windows", action="store_true", help="Só o PC: ADB, Claude e skill")
    parte.add_argument("--so-portal", action="store_true", help="Só o Portal: cadastro e app")
    parser.add_argument("--sim", action="store_true", help="Aceita as perguntas do PC. A janela do Portal continua pedindo")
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
    print("\nPronto. Abra uma conversa nova no Claude e diga: mostra o estado do meu Portal." if tudo
          else "\nFicou algo para trás: veja as linhas com [falta]. Pode rodar de novo.")
    return 0 if tudo else 1


if __name__ == "__main__":
    sys.exit(main())
