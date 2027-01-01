"""Respostas que nao convidam a repetir, anotacoes, instrucoes do Portal e recorte da foto."""

import asyncio
import io

import pytest
from mcp import Client
from PIL import Image

from android_pilot.device import DeviceError
from android_pilot.server import create_server
from portal_mcp import guarda, leitura
from portal_mcp.portal import Portal
from portal_mcp.servidor import criar
from testes.base.fakes import FakeDevice

SO_LEEM = {
    "historico_bateria", "snapshot", "screenshot", "diagnostico", "estado", "video", "quadros", "apps", "ver_pasta", "testar_rede",
    "pronto_para_jogar", "erros_recentes", "por_que_fechou", "bluetooth", "ps5_na_rede", "testar_cabo",
}  # fmt: skip


def servidor(alvo):
    async def roda():
        async with Client(alvo) as c:
            return c.instructions, {f.name: f for f in (await c.list_tools()).tools}

    return asyncio.run(roda())


def chamar(aparelho, nome, **dados):
    async def roda():
        async with Client(create_server(aparelho)) as c:
            return await c.call_tool(nome, dados)

    return asyncio.run(roda())


def test_toda_ferramenta_tem_anotacao_e_so_estas_sao_de_leitura():
    _, todas = servidor(criar(Portal()))
    assert all(f.annotations for f in todas.values())
    assert {n for n, f in todas.items() if f.annotations.read_only_hint} == SO_LEEM
    for nome in ("tap", "key", "type", "fechar_app", "instalar_apk", "desinstalar_app", "reiniciar"):
        assert todas[nome].annotations.destructive_hint is True


def test_instrucoes_falam_do_portal_e_cabem():
    texto, _ = servidor(criar(Portal()))
    assert len(texto) < 4096
    for termo in ("PlayStation Portal", "estado", "app_esperado", "USB Hub", "do not retry", "then_snapshot"):
        assert termo in texto


def test_acao_enviada_nao_vira_erro_quando_a_leitura_falha(monkeypatch):
    aparelho = FakeDevice()

    def falha():
        raise DeviceError("sem tela.")

    monkeypatch.setattr(aparelho, "ui_dump", falha)
    r = chamar(aparelho, "key", key="HOME", then_snapshot=True)
    assert not r.is_error
    assert "Pressed HOME" in r.content[0].text and "Não repita" in r.content[0].text


def foto():
    b = io.BytesIO()
    Image.new("RGBA", (1920, 1080), "red").save(b, "PNG")
    return b.getvalue()


def test_recorte_sai_sem_reduzir():
    aviso, imagem = chamar(FakeDevice(screenshot_png=foto()), "screenshot", regiao=[60, 60, 360, 240]).content
    assert "foto inteira" in aviso.text
    import base64

    assert Image.open(io.BytesIO(base64.b64decode(imagem.data))).size == (500, 300)


@pytest.mark.parametrize("regiao", [[0, 0, 10], [10, 0, 10, 20], [0, 0, 5000, 20], [-1, 0, 10, 10]])
def test_recorte_invalido(regiao):
    assert chamar(FakeDevice(screenshot_png=foto()), "screenshot", regiao=regiao).is_error


def test_botoes_validos_sao_os_da_trava():
    for b in guarda.BOTOES:
        assert guarda.controle([b.lower()], 100)
    with pytest.raises(guarda.Bloqueado, match="THUMBL"):
        guarda.controle(["CROSS"], 100)


def test_pasta():
    assert leitura.pasta(
        "total 8\n-rw-rw---- 1 u0_a100 media_rw 1080434 2027-01-01 03:11 um nome.apk\n"
        "drwxrwx--- 2 u0_a100 media_rw 4096 2026-12-31 21:41 Jogos\nlinha estranha\n"
    ) == ["um nome.apk  (1.1 MB, 2027-01-01 03:11)", "Jogos/  (pasta, 2026-12-31 21:41)", "linha estranha"]


def test_sugere_mas_nao_escolhe_pelo_parecido():
    with pytest.raises(ValueError, match="Parecidos: com.google.android.youtube"):
        Portal().resolver("YouTub3", {"com.google.android.youtube"})
