"""A confirmação roda em outro processo para poder fechar a janela ao vencer o prazo."""

import ctypes
import subprocess
import sys
from pathlib import Path

PRAZO = 60


def perguntar(acao: str) -> bool:
    if sys.platform != "win32" or not acao or not acao.isprintable() or len(acao) > 900:
        return False
    try:
        resultado = subprocess.run(
            [sys.executable, "-I", str(Path(__file__).resolve())],
            input=acao.encode("utf-8"),
            capture_output=True,
            timeout=PRAZO,
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return resultado.returncode == 0 and resultado.stdout == b"SIM"


def janela(acao: str) -> bool:
    # MB_YESNOCANCEL | MB_ICONWARNING | MB_DEFBUTTON2 (Não) | MB_TOPMOST
    opcoes = 0x03 | 0x30 | 0x100 | 0x40000
    texto = (
        f"Permitir esta ação no PlayStation Portal?\nAllow this action on the PlayStation Portal?\n\n{acao}\n\n"
        f"Sem resposta em {PRAZO} segundos, a ação será recusada.\nNo answer within {PRAZO} seconds means no."
    )
    return ctypes.windll.user32.MessageBoxW(None, texto, "Portal MCP · Confirmação / Confirmation", opcoes) == 6  # IDYES


if __name__ == "__main__":
    if janela(sys.stdin.buffer.read().decode("utf-8")):
        sys.stdout.buffer.write(b"SIM")
