"""Regressões das ações por referência, rótulo e aplicativo de destino."""

import asyncio

import pytest
from mcp import Client

from portal_mcp import guarda
from portal_mcp.portal import Portal
from portal_mcp.servidor import criar
from testes.test_portal import usar

pytest_plugins = ["testes.test_portal"]


def arvore(pacote, rotulos=("Ações",), habilitado=True, senha=False, campo=False):
    classe = "EditText" if campo else "Button"
    itens = "".join(
        f'<node package="{pacote}" text="{r}" enabled="{str(habilitado).lower()}" class="android.widget.{classe}" '
        f'password="{str(senha).lower()}" focused="true" clickable="true" bounds="[10,20][110,120]"/>'
        for r in rotulos
    )
    return f'<hierarchy><node package="{pacote}" bounds="[0,0][400,200]">{itens}</node></hierarchy>'


def entradas(a):
    return [cmd for tipo, cmd in a.feito if tipo == "shell" and cmd.startswith(("input ", guarda.EIXO))]


def test_toque_direto_com_uma_leitura(adb):
    adb.tela = arvore(adb.frente)
    erro, texto = usar(Portal(), "tap", texto="acoes", app_esperado=adb.frente)
    assert not erro and "Ações" in texto
    assert entradas(adb) == ["input tap 60 70"]
    assert adb.feito.count(("shell", guarda.LER_TELA)) == 1


@pytest.mark.parametrize("rotulos,habilitado", [(("Ações", "Acoes"), True), (("Ações",), False), (("Ações 2",), True)])
def test_rotulo_precisa_ser_unico_exato_e_ativo(adb, rotulos, habilitado):
    adb.tela = arvore(adb.frente, rotulos, habilitado)
    assert usar(Portal(), "tap", texto="acoes")[0]
    assert not entradas(adb)


@pytest.mark.parametrize(
    "nome,args",
    [
        ("tap", {"x": 2, "y": 3}),
        ("tap", {"texto": "ações"}),
        ("swipe", {"direction": "up"}),
        ("controle", {"botoes": ["A"]}),
        ("analogico", {"x": 10, "y": 80}),
        ("key", {"key": "HOME"}),
        ("type", {"text": "oi"}),
    ],
)
def test_nao_envia_para_outro_app(adb, nome, args):
    adb.tela = arvore(adb.frente)
    erro, msg = usar(Portal(), nome, app_esperado="org.outro.app", **args)
    assert erro and "esperado" in msg
    assert not entradas(adb)


def test_referencia_mesmo_rotulo_outro_pacote(adb):
    async def executar():
        async with Client(criar(Portal())) as c:
            adb.tela = arvore(adb.frente)
            await c.call_tool("snapshot", {})
            adb.frente = "org.app.outro"
            adb.tela = arvore(adb.frente)
            return await c.call_tool("tap", {"ref": "e1"})

    assert asyncio.run(executar()).is_error
    assert not entradas(adb)


def test_troca_durante_localizacao_recusada_e_descartada(adb, monkeypatch):
    p = Portal()
    adb.tela = arvore(adb.frente)
    original = adb.responde

    def responder(serie, args):
        if args == ("shell", guarda.LER_TELA):
            adb.frente = "com.outro.app"
        return original(serie, args)

    monkeypatch.setattr(adb, "responde", responder)
    assert usar(p, "tap", texto="Ações")[0]
    assert not entradas(adb) and p._gesto is None
    adb.tela = arvore(adb.frente, ("Apagar tudo",))
    assert usar(p, "tap", x=10, y=20)[0]
    assert not entradas(adb)
    assert adb.feito.count(("shell", guarda.LER_TELA)) == 2


def test_apos_toque_janela_muda_antes_de_limpar(adb, monkeypatch):
    adb.tela = arvore(adb.frente, campo=True)
    original = adb.responde

    def responder(serie, args):
        if args == ("shell", "input tap 60 70"):
            adb.frente = "com.outro.app"
            adb.tela = arvore(adb.frente, campo=True)
        return original(serie, args)

    monkeypatch.setattr(adb, "responde", responder)

    async def executar():
        async with Client(criar(Portal())) as c:
            await c.call_tool("snapshot", {})
            return await c.call_tool("type", {"ref": "e1", "text": "ok", "clear": True, "submit": True})

    assert asyncio.run(executar()).is_error
    assert entradas(adb) == ["input tap 60 70"]


@pytest.mark.parametrize("texto", ["oi", "olá"])
def test_senha_bloqueada_mesmo_sem_ref(adb, texto):
    adb.apps.add(guarda.PAINEL)
    adb.tela = arvore(adb.frente, senha=True, campo=True)
    assert usar(Portal(), "type", text=texto)[0]
    assert not entradas(adb)
    assert not [a for a in adb.feito if a[1].startswith(guarda.COPIAR)]


def test_adb_geral_apenas_para_descoberta(adb):
    with pytest.raises(guarda.Bloqueado):
        Portal()._adb_geral("shell", "input tap 1 2")
    assert not adb.feito


def test_reconexao_reevalia_painel_instalado_depois(adb):
    p = Portal()
    p.connect()
    p.prop("ro.serialno")
    adb.apps.add(guarda.PAINEL)
    adb.resposta = "Result: Bundle[{portal=PAUSA}]"
    p.usar("cabo")
    with pytest.raises(guarda.Bloqueado, match="pausado"):
        p.key("ENTER")
    assert not entradas(adb)


def test_aguarda_texto_sem_repetir_entrada(adb, monkeypatch):
    original = adb.responde
    telas = iter([arvore(adb.frente, ("Aguarde",)), arvore(adb.frente, ("Outra opção", "Concluído"))])

    def responder(serie, args):
        if args == ("shell", guarda.LER_TELA):
            return next(telas)
        return original(serie, args)

    monkeypatch.setattr(adb, "responde", responder)
    erro, msg = usar(Portal(), "snapshot", buscar="concluido", aguardar_segundos=20)
    assert not erro and "e2 " in msg and "Concluído" in msg and not entradas(adb)
    assert adb.feito.count(("shell", guarda.LER_TELA)) == 2


def test_aguarda_termina_sem_correspondencia(adb):
    adb.tela = arvore(adb.frente)
    erro, msg = usar(Portal(), "snapshot", buscar="button", aguardar_segundos=1)
    assert not erro and "Tempo esgotado" in msg and not entradas(adb)


@pytest.mark.parametrize(
    "args",
    [
        {"aguardar_segundos": 1},
        {"buscar": "oi", "aguardar_segundos": 31},
        {"buscar": "oi", "aguardar_segundos": 1, "include_offscreen": True},
    ],
)
def test_espera_recusa_parametros_invalidos(adb, args):
    assert usar(Portal(), "snapshot", **args)[0]
    assert not adb.feito
