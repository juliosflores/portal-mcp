"""Inicia o MCP do Portal. O Claude chama este arquivo; nao precisa abrir a mao."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from portal_mcp.portal import Portal, achar_adb
from portal_mcp.servidor import criar

if __name__ == "__main__":
    criar(Portal(achar_adb())).run(transport="stdio")
