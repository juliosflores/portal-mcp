"""Instala o Portal MCP no Windows e o app no Portal. Chamado pelo Instalar.cmd; pode rodar de novo sem estragar nada."""

import argparse
import asyncio
import ctypes
import hashlib
import http.client
import io
import os
import re
import shutil
import socket
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

import configurar
from android_pilot.device import DeviceError
from portal_mcp.portal import RAIZ, Portal, achar_adb

# O app publicado. Trocar os tres juntos a cada versao nova.
APK_NOME = "Portal-MCP-1.1.0-beta1.apk"
APK_URL = f"https://github.com/juliosflores/portal-mcp/releases/download/v1.1.0-beta1/{APK_NOME}"
APK_SHA256 = "5973b12c481489320aec8604b33a3882f7b48d36fab2ad57b4121115503d2210"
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


def explicar(erro: BaseException) -> str:
    """Erro que ninguem previu, com uma frase que diz o que fazer. Nunca mostra o texto cru: pode ter dado pessoal."""
    if isinstance(erro, configurar.Falta):
        return fala(str(erro), erro.ingles)
    if isinstance(erro, DeviceError):
        return faltas()["adb"]
    if isinstance(erro, OSError) and erro.filename:
        pasta = Path(os.fsdecode(erro.filename)).parent
        return fala(
            f"Não consegui gravar em {pasta}. Veja se há espaço no disco, ou mova a pasta do programa para Documentos.",
            f"I could not write to {pasta}. Check the disk space, or move the program folder to Documents.",
        )
    return fala(
        f"Algo falhou ({type(erro).__name__}). Feche, abra o Instalar.cmd e tente de novo.",
        f"Something failed ({type(erro).__name__}). Close this, open Instalar.cmd and try again.",
    )


def faltas() -> dict[str, str]:
    """O que dizer em cada `configurar.situacao_usb`."""
    return {
        "vazio": fala(
            "Ainda não achei o Portal. O botão USB Hub tem que mostrar USB-C. Se já mostra, troque o cabo: alguns só carregam.",
            "No Portal yet. The USB Hub tile must say USB-C. If it does, try another cable: some only charge.",
        ),
        "permitir": fala(
            "Falta a permissão. Olhe a tela do Portal e toque em Permitir. Não apareceu nada? Tire o cabo e ligue de novo. "
            "Se for um celular, tire-o do PC.",
            "Permission is missing. Look at the Portal screen and tap Allow. Nothing there? Unplug the cable and plug it "
            "back in. If it is a phone, unplug it from the PC.",
        ),
        "offline": fala(
            "O Portal não respondeu. Tire o cabo, espere 5 segundos e ligue de novo.",
            "The Portal did not answer. Unplug the cable, wait 5 seconds and plug it back in.",
        ),
        "outro": fala(
            "Achei outro aparelho, e não vou mexer nele. Falta o Portal: ligue o cabo nele e deixe o USB Hub em USB-C.",
            "I found another device and will leave it alone. The Portal is missing: plug it in and set USB Hub to USB-C.",
        ),
        "dois": fala("Há dois Portals no cabo. Deixe só um.", "Two Portals are plugged in. Leave only one."),
        "adb": fala(
            "O ADB não respondeu. Espere um pouco; se continuar, reinicie o PC e abra o Instalar.cmd de novo.",
            "ADB did not answer. Wait a moment; if it goes on, restart the PC and open Instalar.cmd again.",
        ),
    }


def olhar_usb() -> str:
    try:
        return configurar.situacao_usb(Portal(achar_adb())._adb_geral("devices", "-l"))
    except (DeviceError, OSError):
        return "adb"


def cadastrado() -> bool:
    return (RAIZ / "serie.txt").exists() or bool(os.environ.get("PORTAL_SERIE"))


def python_com_console() -> str:
    """A janela roda no pythonw. Com ele no servidor, cada comando do ADB abriria uma janela preta na tela."""
    python = Path(sys.executable).with_name("python.exe")
    return str(python) if python.is_file() else sys.executable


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
            if getattr(resposta, "length", None):  # a conexao caiu no meio: o read nao avisa
                raise OSError
    except urllib.error.HTTPError as erro:
        print(
            fala(
                f"[falta] O site recusou o download (erro {erro.code}). Tente de novo mais tarde.",
                f"[missing] The site refused the download (error {erro.code}). Try again later.",
            )
        )
        return None
    except (OSError, http.client.HTTPException):
        print(
            fala(
                "[falta] Não consegui baixar. Confira a internet e a data do PC, e tente de novo.",
                "[missing] Download failed. Check the internet and the PC's date, then try again.",
            )
        )
        return None
    if hashlib.sha256(dados).hexdigest() != sha256:
        print(
            fala(
                "[falta] O arquivo baixado não confere com o publicado. Joguei fora. Tente de novo; se repetir, baixe a versão nova do programa.",
                "[missing] The downloaded file does not match the published one. I threw it away. Try again; if it repeats, get the newest version of this program.",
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
                "[falta] Outro programa de Android está usando um ADB diferente. Feche-o e tente de novo. Se continuar, reinicie o PC.",
                "[missing] Another Android program is running a different ADB. Close it and try again. If it goes on, restart the PC.",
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
        # O adb.exe por ultimo: se alguem fechar no meio, a falta dele faz baixar de novo.
        z.extractall(RAIZ / "ferramentas", sorted(z.namelist(), key=lambda n: n.endswith("/adb.exe")))
    print(fala("[ok] ADB pronto, dentro desta pasta.", "[ok] ADB ready, inside this folder."))
    return True


def _desta_pasta(saida: str) -> bool:
    """Compara o arquivo, e nao o texto: a mesma pasta pode ter dois caminhos (atalho de pasta do Windows)."""
    m = re.search(r"^\s*Args:\s*(.+iniciar\.py)\s*$", saida, re.M)
    try:
        return bool(m) and os.path.samefile(m[1], RAIZ / "iniciar.py")
    except OSError:
        return False


def achar_claude() -> str | None:
    """Claude recem-instalado ainda nao esta no PATH de quem ja estava aberto."""
    if achado := shutil.which("claude"):
        return achado
    lugares = (Path.home() / ".local/bin/claude.exe", Path(os.environ.get("APPDATA", "")) / "npm/claude.cmd")
    return next((str(p) for p in lugares if p.is_absolute() and p.is_file()), None)


def registrar(sim: bool) -> bool:
    """Registra o servidor no Claude Code do usuario e copia a skill."""
    claude = achar_claude()
    if not claude:
        print(
            fala(
                "[falta] Claude Code não encontrado. Instale em https://claude.com/claude-code e tente de novo.",
                "[missing] Claude Code not found. Get it at https://claude.com/claude-code and try again.",
            )
        )
        return False
    python, iniciar = Path(python_com_console()).as_posix(), (RAIZ / "iniciar.py").as_posix()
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
                "[falta] O Claude já tem um servidor chamado portal, em outra pasta. Não troquei. Para usar esta pasta, rode "
                "no terminal: claude mcp remove portal -s user   e tente de novo.",
                "[missing] Claude already has a server named portal in another folder. I left it alone. To use this folder, "
                "run in a terminal: claude mcp remove portal -s user   and try again.",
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
    if cadastrado():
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
        situacao = olhar_usb()
        try:
            if situacao == "pronto":
                configurar.vincular(RAIZ / "serie.txt")
                return True
            texto = faltas()[situacao]
        except (ValueError, DeviceError, OSError) as erro:
            texto = explicar(erro)
        print(fala(f"[falta] {texto}", f"[missing] {texto}"))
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


def explicar_recusa(texto: str) -> str:
    """O MCP responde para uma IA e em portugues. Aqui quem le e a pessoa: diz o que fazer, no idioma dela."""
    limpo = "".join(c for c in unicodedata.normalize("NFKD", texto.casefold()) if not unicodedata.combining(c))
    conhecidos = (
        (
            "acao recusada, expirada",
            "Não instalei: você clicou em Não ou passaram os 60 segundos. Tente de novo e clique em Sim.",
            "Not installed: you clicked No or the 60 seconds ran out. Try again and click Yes.",
        ),
        (
            "mcp pausado",
            "O acesso está em pausa. No Portal, abra o app Portal MCP, retome o acesso e tente de novo.",
            "Access is paused. On the Portal, open the Portal MCP app, resume access and try again.",
        ),
        (
            "o portal nao apareceu",
            "Não achei o Portal. Ligue a tela, ponha o cabo e deixe o USB Hub em USB-C. "
            "Trocou de Portal? Apague o serie.txt da pasta deste programa e comece de novo.",
            "I did not find the Portal. Turn on its screen, plug in the cable and set USB Hub to USB-C. "
            "New Portal? Delete serie.txt from this program's folder and start again.",
        ),
        (
            "saiu da conexao|timed out",
            "A conexão caiu no meio. Veja se o Portal MCP já está na lista de apps do Portal. Se não está, confira o cabo e repita.",
            "The connection dropped midway. See if Portal MCP is in the Portal's app list. If not, check the cable and repeat.",
        ),
        (
            "install_failed_update_incompatible|signatures do not match",
            "O Portal tem um Portal MCP de outra origem. Desinstale esse app no Portal e tente de novo.",
            "The Portal has a Portal MCP from another source. Uninstall that app on the Portal and try again.",
        ),
        (
            "install_failed_version_downgrade",
            "O Portal já tem uma versão mais nova do app. Não precisa instalar esta.",
            "The Portal already has a newer version of the app. You do not need this one.",
        ),
        (
            "install_failed_insufficient_storage|not enough space",
            "Falta espaço no Portal. Apague algum jogo ou vídeo dele e tente de novo.",
            "The Portal is out of space. Delete a game or video from it and try again.",
        ),
    )
    for chaves, portugues, ingles in conhecidos:
        if re.search(chaves, limpo):
            return fala(portugues, ingles)
    texto = texto.removeprefix("Error executing tool instalar_apk: ").rstrip(" .")
    return fala(
        f"App não instalado. Confira o cabo e tente de novo. Motivo: {texto}.",
        f"App not installed. Check the cable and try again. Reason: {texto}.",
    )


async def _mandar(apk: Path) -> tuple[bool, str]:
    env = {k: os.environ[k] for k in ("PORTAL_SERIE", "ADB_PATH", "LOCALAPPDATA") if k in os.environ}
    servidor = stdio_client(StdioServerParameters(command=python_com_console(), args=[str(RAIZ / "iniciar.py")], env=env))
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
        ok, texto = False, fala(
            "o programa não respondeu",
            "the program did not answer",
        )
    if ok:
        print(fala("[ok] App instalado no Portal.", "[ok] App installed on the Portal."))
    else:
        texto = explicar_recusa(texto)
        print(fala(f"[falta] {texto}", f"[missing] {texto}"))
    return ok


def tentar(passo, *args) -> bool:
    """Um passo que quebra vira uma linha de falta, e os outros continuam."""
    try:
        return passo(*args)
    except Exception as erro:
        texto = explicar(erro)
        print(fala(f"[falta] {texto}", f"[missing] {texto}"))
        return False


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
    tudo = adb = tentar(preparar_adb, opcoes.sim)
    if not opcoes.so_portal:
        print("\n== Windows")
        tudo = tentar(registrar, opcoes.sim) and tudo
    if not opcoes.so_windows:
        print("\n== Portal")
        tudo = adb and tentar(vincular) and tentar(instalar_app, opcoes.sim) and tudo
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
