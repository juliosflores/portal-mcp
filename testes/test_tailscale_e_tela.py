"""Tailscale e tempo de tela, com adb de mentira."""

import pytest

from android_pilot.device import DeviceError
from portal_mcp import guarda
from portal_mcp import portal as modulo
from portal_mcp.portal import Portal
from testes.test_portal import CABO, MDNS, WIFI, usar
from testes.test_portal import adb as adb

IP = "100.100.1.2"
REMOTO = f"{IP}:40123      device product:bengal_515 model:PlayStation_Portal device:bengal_515 transport_id:31"
CONSULTA = "settings get system screen_off_timeout"


@pytest.fixture
def rede(adb, monkeypatch):
    original = adb.responde
    adb.vpn, adb.vpn_funciona, adb.tempo, adb.remoto = False, True, "60000", True
    adb.mdns = MDNS

    def responde(serie, args):
        match args:
            case ("shell", guarda.REDE_TAILSCALE):
                return "    inet 192.168.0.18/24 scope global wlan0\n" + (f"    inet {IP}/32 scope global tun0\n" * adb.vpn)
            case ("shell", c) if c in guarda.TAILSCALE.values():
                if adb.vpn_funciona:
                    adb.vpn = "DISCONNECT" not in c
                return "Broadcast completed: result=0"
            case ("shell", c) if c == CONSULTA:
                return adb.tempo
            case ("shell", c) if c in guarda.TEMPO_TELA.values():
                adb.tempo = c.split()[-1]
                return ""
            case ("connect", e) if e.startswith("100."):
                if adb.remoto:
                    adb.aparelhos.append(REMOTO.replace("40123", e.split(":")[1]))
                return ""
        return original(serie, args)

    monkeypatch.setattr(adb, "responde", responde)
    return adb


def test_liga_anota_e_reconecta_de_fora(rede):
    erro, texto = usar(Portal(), "tailscale", ligado=True)
    assert not erro and rede.vpn and IP not in texto
    assert modulo.TAILSCALE.read_text().strip() == f"{IP}:40123"
    rede.aparelhos, rede.mdns = [], ""
    p = Portal()
    assert p.conexao() == "Tailscale"
    erro, texto = usar(p, "tailscale", ligado=False)
    assert erro and rede.vpn  # nao corta o proprio caminho


def test_porta_nova_informada_pelo_dono(rede):
    modulo.TAILSCALE.write_text(f"{IP}:40123")
    rede.aparelhos = []
    assert usar(Portal(), "reconectar", via="tailscale", porta=41000) == (False, "Conectado por Tailscale")
    assert ("connect", f"{IP}:41000") in rede.feito
    assert usar(Portal(), "reconectar", via="wifi", porta=41000)[0]


def test_sem_endereco_ou_sem_resposta_explica(rede):
    rede.aparelhos, rede.remoto = [], False
    with pytest.raises(DeviceError, match="ainda nao sei"):
        Portal().conectar_tailscale()
    modulo.TAILSCALE.write_text(f"{IP}:40123")
    with pytest.raises(DeviceError, match="porta"):
        Portal().conectar_tailscale()


def test_outro_aparelho_no_mesmo_ip_e_recusado(rede, monkeypatch):
    modulo.TAILSCALE.write_text(f"{IP}:40123")
    monkeypatch.setattr(Portal, "_e_o_portal", lambda *_: False)
    with pytest.raises(DeviceError):
        Portal().conectar_tailscale()


def test_wifi_nao_confunde_com_tailscale(rede):
    rede.aparelhos = [REMOTO, WIFI]
    p = Portal()
    assert p.usar("wifi") == "Wi-Fi" and p.serial.startswith("192.168.")


def test_tailscale_que_nao_muda_vira_erro(rede):
    rede.vpn_funciona = False
    assert usar(Portal(), "tailscale", ligado=True)[0]
    assert sum(a[1:] == (guarda.TAILSCALE[True],) for a in rede.feito) == 1


def test_app_parado_abre_liga_e_volta(rede, monkeypatch):
    rede.apps.add("com.tailscale.ipn")
    rede.vpn_funciona = False
    abrir = Portal.abrir

    def abriu(self, pacote):
        rede.vpn_funciona = rede.vpn_funciona or pacote == "com.tailscale.ipn"
        return abrir(self, pacote)

    monkeypatch.setattr(Portal, "abrir", abriu)
    assert not usar(Portal(), "tailscale", ligado=True)[0]
    assert rede.vpn and rede.frente == "com.kyozx.portalhome"


def test_tempo_de_tela(rede):
    erro, texto = usar(Portal(), "tempo_de_tela", minutos=30)
    assert not erro and rede.tempo == "1800000" and "antes: 1 min" in texto
    assert usar(Portal(), "tempo_de_tela", minutos=999)[0]


@pytest.mark.parametrize("cmd", [
    "settings put system screen_off_timeout 0", "settings put system screen_off_timeout 2147483647",
    "settings put secure lockscreen.disabled 1", "locksettings clear", "locksettings set-disabled true",
    guarda.TAILSCALE[True] + " --es x y", guarda.TAILSCALE[True].replace("com.tailscale", "com.outro"),
])  # fmt: skip
def test_vizinhos_perigosos_recusados(cmd):
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", cmd))


@pytest.mark.parametrize("ip,ok", [("100.64.0.1", True), ("100.127.255.254", True), ("100.63.0.1", False), ("100.128.0.1", False)])
def test_faixa_do_tailscale(ip, ok):
    if ok:
        guarda.conferir(("connect", f"{ip}:40123"))
    else:
        with pytest.raises(guarda.Bloqueado):
            guarda.conferir(("connect", f"{ip}:40123"))


def test_cabo_continua_primeiro(rede):
    rede.aparelhos = [REMOTO, CABO]
    assert Portal().conexao() == "cabo"
