"""Botao em jogo sem ler o texto da tela: so quando o app e baixado, declarado e esta na frente."""

import pytest

from portal_mcp import guarda
from portal_mcp.portal import Portal
from testes.test_portal import adb, usar  # noqa: F401

JOGO = "org.ppsspp.ppsspp"


def _leu_tela(falso):
    return ("shell", guarda.LER_TELA) in falso.feito


def _enviou(falso):
    return [a for a in falso.feito if a[0] == "shell" and a[1].startswith((guarda.JOGO, guarda.EIXO))]


@pytest.fixture
def jogo(adb):  # noqa: F811
    adb.apps.add(JOGO)
    adb.frente = JOGO
    adb.tela = ""  # jogo de verdade costuma nao devolver texto nenhum
    return adb


@pytest.mark.parametrize("nome,args", [("controle", {"botoes": ["A"]}), ("analogico", {"x": 50, "y": 0})])
def test_jogo_declarado_nao_le_a_tela(jogo, nome, args):
    erro, _ = usar(Portal(), nome, app_esperado=JOGO, **args)
    assert not erro and len(_enviou(jogo)) == 1 and not _leu_tela(jogo)
    assert jogo.feito.count(("shell", "dumpsys window")) == 2


def test_sem_declarar_continua_lendo_e_recusa(jogo):
    assert usar(Portal(), "controle", botoes=["A"])[0]
    assert _leu_tela(jogo) and not _enviou(jogo)


@pytest.mark.parametrize("frente", ["com.android.systemui", "android", "com.sony.systemupdate", "com.android.settings"])
def test_aviso_do_sistema_por_cima_bloqueia(jogo, frente):
    jogo.frente = frente
    assert usar(Portal(), "controle", botoes=["A"], app_esperado=JOGO)[0]
    assert not _enviou(jogo)


def test_janela_que_muda_no_meio_bloqueia(jogo, monkeypatch):
    original, vezes = jogo.responde, []

    def responde(serie, args):
        if args == ("shell", "dumpsys window"):
            vezes.append(1)
            jogo.frente = JOGO if len(vezes) == 1 else "com.sony.aviso"
        return original(serie, args)

    monkeypatch.setattr(jogo, "responde", responde)
    assert usar(Portal(), "controle", botoes=["A"], app_esperado=JOGO)[0]
    assert len(vezes) == 2 and not _enviou(jogo)


@pytest.mark.parametrize("app", ["com.sony.remoto", "com.qhen", "com.kyozx.portalhome", "com.topjohnwu.magisk"])
def test_app_do_sistema_ou_que_mexe_nele_le_a_tela(jogo, app):
    if app != "com.sony.remoto":  # este nao aparece entre os baixados
        jogo.apps.add(app)
    jogo.frente = app
    assert usar(Portal(), "controle", botoes=["A"], app_esperado=app)[0]
    assert _leu_tela(jogo) and not _enviou(jogo)


def test_toque_e_tecla_nunca_pulam_a_leitura(jogo):
    for nome, args in [("tap", {"x": 5, "y": 5}), ("key", {"key": "ENTER"})]:
        jogo.feito.clear()
        assert usar(Portal(), nome, app_esperado=JOGO, **args)[0]
        assert _leu_tela(jogo)


def test_pausa_vale_no_caminho_curto(jogo):
    jogo.apps.add(guarda.PAINEL)
    jogo.resposta = "Result: Bundle[{portal=PAUSA}]"
    assert usar(Portal(), "controle", botoes=["A"], app_esperado=JOGO)[0]
    assert not _enviou(jogo)


def test_tecla_de_desligar_fora_da_lista():
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", "input keyevent KEYCODE_POWER"))
