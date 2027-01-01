"""Ferramenta nova sem documentacao nao passa: os dois README listam todas e dizem o numero certo."""

import asyncio
import re
from pathlib import Path

import pytest
from mcp import Client

from portal_mcp.portal import Portal
from portal_mcp.servidor import criar

RAIZ = Path(__file__).resolve().parent.parent


def ferramentas() -> set[str]:
    async def roda():
        async with Client(criar(Portal())) as c:
            return {t.name for t in (await c.list_tools()).tools}

    return asyncio.run(roda())


@pytest.mark.parametrize("arquivo,palavra", [("README.md", "tools"), ("README.pt-BR.md", "ferramentas")])
def test_readme_lista_todas_as_ferramentas(arquivo, palavra):
    texto, todas = (RAIZ / arquivo).read_text(encoding="utf-8"), ferramentas()
    assert not [n for n in sorted(todas) if f"`{n}`" not in texto]
    numeros = {int(n) for n in re.findall(rf"(\d+) {palavra}\b", texto)}
    assert numeros == {len(todas)}
