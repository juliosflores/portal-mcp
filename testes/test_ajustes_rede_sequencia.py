"""Brilho, volume, teste de rede, erros e sequencia de botoes, com adb de mentira."""

import pytest

from android_pilot.device import DeviceError
from portal_mcp import guarda, leitura
from portal_mcp import portal as modulo
from portal_mcp.portal import Portal
from testes.test_jogo_direto import JOGO, _enviou, _leu_tela
from testes.test_jogo_direto import jogo as jogo
from testes.test_portal import adb as adb
from testes.test_portal import usar

PING = "10 packets transmitted, 10 received, 0% packet loss, time 1810ms\nrtt min/avg/max/mdev = 2.1/4.0/9.9/2.0 ms\n"
QUEDA = """--------- beginning of crash
01-01 01:18:45.503 10991 11098 E AndroidRuntime: FATAL EXCEPTION: ConnectivityThread
01-01 01:18:45.503 10991 11098 E AndroidRuntime: Process: com.exemplo.app, PID: 10991
01-01 01:18:45.503 10991 11098 E AndroidRuntime: java.lang.ClassCastException: fulano@exemplo.com
01-01 01:18:45.503 10991 11098 E AndroidRuntime: \tat com.exemplo.app.X.y(Unknown Source:102)
01-01 01:20:00.100   200   200 F DEBUG   : pid: 1, tid: 1, name: x  >>> com.exemplo.jogo <<<
01-01 01:20:00.100   200   200 F DEBUG   : signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x0
"""


@pytest.fixture
def ajustes(adb, monkeypatch):
    original = adb.responde
    adb.brilho, adb.volume, adb.rota, adb.ping = "255", 8, "wlan0", PING

    def responde(serie, args):
        c = args[1] if args[0] == "shell" else ""
        if c == "settings get system screen_brightness":
            return adb.brilho
        if c.startswith(guarda.BRILHO):
            adb.brilho = c.split()[-1]
        elif c.startswith(guarda.VOLUME + "--set"):
            adb.volume = int(c.split()[-1])
        elif c == guarda.VOLUME + "--get":
            return f"[V] volume is {adb.volume} in range [0..15]"
        elif c == guarda.ROTEADOR:
            return "default via 192.168.0.1 dev wlan0 table 1021 proto dhcp\n192.168.0.0/24 proto kernel"
        elif c.startswith("ip route get"):
            return f"{c.split()[-1]} dev {adb.rota} table 1021 src 192.168.0.18"
        elif c.startswith("ping "):
            if not adb.ping:
                raise DeviceError("saiu com 1")
            return adb.ping
        elif c == guarda.ERROS:
            return QUEDA
        return original(serie, args)

    monkeypatch.setattr(adb, "responde", responde)
    return adb


def test_brilho(ajustes):
    assert usar(Portal(), "brilho", porcento=40) == (False, "Brilho em 40%") and ajustes.brilho == "102"
    assert usar(Portal(), "brilho", porcento=0)[0] and ajustes.brilho == "102"


def test_volume(ajustes):
    assert usar(Portal(), "volume") == (False, "Volume em 53%")
    assert not usar(Portal(), "volume", porcento=100)[0] and ajustes.volume == 15
    assert usar(Portal(), "volume", porcento=101)[0]


def test_rede_boa_e_sem_ip_na_resposta(ajustes):
    erro, texto = usar(Portal(), "testar_rede")
    assert not erro and "media 4 ms" in texto and "Bom" in texto and "192.168" not in texto and "Tailscale" not in texto


def test_rede_pelo_tailscale_avisa(ajustes):
    ajustes.rota = "tun1"
    assert "passa pelo Tailscale" in usar(Portal(), "testar_rede", ip="192.168.0.7")[1]


def test_rede_sem_resposta(ajustes):
    ajustes.ping = ""
    erro, texto = usar(Portal(), "testar_rede", ip="192.168.0.7")
    assert not erro and "nao respondeu" in texto


@pytest.mark.parametrize("ip", ["8.8.8.8", "192.168.0.1; reboot", "127.0.0.1", "casa", "::1"])
def test_rede_so_na_casa(ajustes, ip):
    assert usar(Portal(), "testar_rede", ip=ip)[0]
    assert not any("ping" in str(a) for a in ajustes.feito)
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", f"ping -c 10 -i 0.2 -W 1 {ip}"))


def test_erros_sem_a_mensagem(ajustes):
    assert leitura.erros(QUEDA) == [
        ("01-01 01:18", "com.exemplo.app", "ClassCastException"),
        ("01-01 01:20", "com.exemplo.jogo", "SIGSEGV"),
    ]
    assert "fulano" not in usar(Portal(), "erros_recentes")[1]


MENU = [{"botoes": ["DOWN"], "ms": 80}, {"botoes": ["L1", "A"], "espera": 200}, {"botoes": ["A"]}]


def test_sequencia_sai_num_envio_so(jogo):
    erro, texto = usar(Portal(), "sequencia", passos=MENU, app_esperado=JOGO)
    assert (erro, texto) == (False, "Enviado: DOWN, L1+A, A")
    assert len(_enviou(jogo)) == 1 and not _leu_tela(jogo)


def test_sequencia_fora_de_jogo_e_recusada(jogo):
    jogo.frente = "com.kyozx.portalhome"
    assert usar(Portal(), "sequencia", passos=MENU, app_esperado="com.kyozx.portalhome")[0]
    jogo.frente = "com.sony.aviso"
    assert usar(Portal(), "sequencia", passos=MENU, app_esperado=JOGO)[0]
    assert not _enviou(jogo)


@pytest.mark.parametrize(
    "passos",
    [
        MENU[:1],
        MENU * 3,
        [{"botoes": ["A"], "ms": 2000}] * 3,
        [{"botoes": ["HOME"]}] * 2,
        [{"botoes": ["A"], "espera": 5000}] * 2,
        [{"botoes": "A"}] * 2,
        [{"botoes": ["A"], "cmd": "reboot"}] * 2,
    ],
)
def test_sequencia_invalida(jogo, passos):
    assert usar(Portal(), "sequencia", passos=passos, app_esperado=JOGO)[0] and not _enviou(jogo)


CERTA = guarda.sequencia([(["A"], 100, 120), (["B"], 100, 120)])


@pytest.mark.parametrize(
    "comando",
    [
        CERTA + " && reboot",
        CERTA + " && sleep 0.100",
        CERTA.replace("sleep 0.120", "sleep 9.120"),
        CERTA.replace("sleep 0.120", "reboot"),
        CERTA.replace("BUTTON_B", "POWER"),
        CERTA.replace(" && ", "; "),
        guarda.BRILHO + "0",
        guarda.VOLUME + "--set 99",
        "logcat -d",
        "logcat -c",
        "ip route add default via 192.168.0.1",
    ],
)
def test_trava_recusa_variacoes(comando):
    guarda.conferir(("shell", CERTA))
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", comando))


@pytest.mark.parametrize("comando", ["input tap \u0661 \u0662", "input swipe 1 2 3 4 \u0665"])
def test_digito_de_outro_alfabeto_nao_passa(comando):
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", comando))


@pytest.mark.parametrize("onde", ["100.101.102.103:37099", "abcd1234"])
def test_erro_nao_mostra_ip_nem_serie(adb, monkeypatch, onde):
    def falha(*args, timeout=15):
        raise DeviceError(f"adb -s {onde} {args[1]} timed out after 15s")

    p = Portal()
    monkeypatch.setattr(modulo, "_run", falha)
    texto = usar(p, "reconectar", via="tailscale")[1]
    assert "<oculto>" in texto and onde not in texto


def test_queda_no_meio_do_teste_de_rede_nao_vira_sem_resposta(ajustes, monkeypatch):
    original = ajustes.responde

    def responde(serie, args):
        if args[0] == "shell" and args[1].startswith("ping "):
            ajustes.aparelhos = []
            raise DeviceError("device not found")
        return original(serie, args)

    monkeypatch.setattr(ajustes, "responde", responde)
    erro, texto = usar(Portal(), "testar_rede")
    assert erro and "saiu da conexao" in texto


BOM = {
    "bateria": "  level: 80\n  status: 3\n",
    "calor": "Temperature{mValue=45.0, mType=0, mName=CPU0, mStatus=0}",
    "disco": "Filesystem 1K-blocks Used Available Use% Mounted\n/dev/x 6606028 3000000 3606028 50% /data",
    "wifi": 'Wifi is connected to "casa"\nRSSI: -45, Link speed: 433Mbps, Frequency: 5180MHz, IP: /192.168.0.18',
    "usb": "0",
    "tempo": "1800000",
}


@pytest.fixture
def jogar(ajustes, monkeypatch):
    original, ajustes.dados = ajustes.responde, dict(BOM)

    def responde(serie, args):
        d = ajustes.dados
        if args == ("shell", guarda.ESTADO):
            return guarda.SEPARADOR.join([d["bateria"], d["calor"], d["disco"], d["wifi"], "", "", d["usb"], "0"])
        if args == ("shell", "settings get system screen_off_timeout"):
            return d["tempo"]
        return original(serie, args)

    monkeypatch.setattr(ajustes, "responde", responde)
    return ajustes


def test_pronto_para_jogar(jogar):
    assert usar(Portal(), "pronto_para_jogar") == (False, "Pronto para jogar")


@pytest.mark.parametrize(
    "campo, valor, aviso",
    [
        ("usb", "1", "controles parados"),
        ("bateria", "  level: 12\n  status: 3\n", "bateria em 12%"),
        ("calor", BOM["calor"].replace("45.0", "91.0"), "quente: 91.0 C"),
        ("disco", BOM["disco"].replace("3606028 50%", "306028 95%"), "GB livres"),
        ("wifi", BOM["wifi"].replace("-45", "-80"), "Wi-Fi fraco"),
        ("wifi", BOM["wifi"].replace("5180", "2437"), "2,4 GHz"),
        ("wifi", "Wifi is disabled", "sem Wi-Fi"),
        ("tempo", "60000", "apaga em 1 min"),
        ("usb", "", "Nao consegui conferir: controles"),
        ("calor", "", "Nao consegui conferir: temperatura"),
        ("tempo", "null", "Nao consegui conferir: tempo de tela"),
    ],
)
def test_pronto_para_jogar_avisa(jogar, campo, valor, aviso):
    jogar.dados[campo] = valor
    erro, texto = usar(Portal(), "pronto_para_jogar")
    assert not erro and aviso in texto and "192.168" not in texto and "casa" not in texto


def test_pronto_para_jogar_com_rede_ruim(jogar):
    jogar.ping = PING.replace("2.1/4.0/9.9", "9.1/44.0/99.9")
    assert "pode engasgar" in usar(Portal(), "pronto_para_jogar")[1]


def test_pausa_do_dono_para_a_checagem_no_meio(jogar, monkeypatch):
    def pausado(self, comando):
        if comando == guarda.ROTEADOR:
            raise guarda.Bloqueado("MCP pausado")
        return original(self, comando)

    original = Portal.shell
    monkeypatch.setattr(Portal, "shell", pausado)
    erro, texto = usar(Portal(), "pronto_para_jogar")
    assert erro and "pausado" in texto
