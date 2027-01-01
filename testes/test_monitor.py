import asyncio

import pytest

pytest.importorskip("tkinter")
import monitor  # noqa: E402
from portal_mcp import guarda  # noqa: E402
from portal_mcp.portal import Portal  # noqa: E402

pytest_plugins = ["testes.test_portal"]


def test_monitor_apenas_leitura():
    assert monitor.CONSULTAS == {
        "estado": {},
        "diagnostico": {},
        "video": {"segundos": 5},
        "quadros": {"segundos": 3},
        "testar_rede": {},
        "erros_recentes": {},
        "pronto_para_jogar": {},
    }
    assert monitor.CONSULTAS.keys() == monitor.DEMO.keys()


def test_monitor_dados():
    d = monitor.interpretar(monitor.DEMO["estado"])
    assert (d["Bateria"], d["Sinal"], d["CPU"], d["Livre"]) == ("74", "-55", "42.0", "3.4")
    assert d["USB"] == "DualSense"


def test_sensor_faltante():
    d = monitor.interpretar("Temperatura: sem leitura\nWi-Fi: desconectado\nEspaco: sem leitura")
    assert not d["CPU"] and not d["Sinal"] and not d["Livre"]


def test_monitor_recusa_acao(adb):
    with pytest.raises(KeyError):
        asyncio.run(monitor.consultar(Portal(), "reiniciar"))
    assert not adb.feito


def test_monitor_pausado(adb):
    adb.apps.add(guarda.PAINEL)
    adb.resposta = "Result: Bundle[{portal=PAUSA}]"
    with pytest.raises(ValueError, match="Pausa ativa"):
        asyncio.run(monitor.consultar(Portal(), "estado"))
    assert ("shell", guarda.ESTADO) not in adb.feito
