"""Chama as ferramentas no Portal DE VERDADE, pelo mesmo caminho do Claude. Nao e teste automatico.

Uso: python testes/chamar.py <pasta das fotos> estado 'video {"segundos": 5}' screenshot
"""

import asyncio
import base64
import json
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

RAIZ = Path(__file__).resolve().parent.parent


async def main(fotos: Path, chamadas: list[str]) -> None:
    servidor = stdio_client(StdioServerParameters(command=sys.executable, args=[str(RAIZ / "iniciar.py")]))
    codigo = ""
    async with Client(servidor) as cliente:
        for i, chamada in enumerate(chamadas):
            nome, _, dados = chamada.partition(" ")
            if nome == "esperar":
                await asyncio.sleep(float(dados))
                continue
            r = await cliente.call_tool(nome, json.loads(dados.replace("$CODIGO", codigo) or "{}"))
            print(f"--- {chamada}{'  [ERRO]' if r.is_error else ''}")
            for bloco in r.content:
                if hasattr(bloco, "text"):
                    print(bloco.text)
                    if "confirmacao='" in bloco.text:
                        codigo = bloco.text.split("confirmacao='")[1].split("'")[0]
                else:
                    foto = fotos / f"{i}-{nome}.jpg"
                    foto.write_bytes(base64.b64decode(bloco.data))
                    print(foto)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main(Path(sys.argv[1]), sys.argv[2:]))
