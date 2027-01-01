"""Fora de casa, teste do cabo, tamanho das pastas, ping no PS5 e leitura de brilho e tempo de tela. Adb de mentira."""

import pytest

from android_pilot.device import DeviceError
from portal_mcp import guarda, leitura, ps5
from portal_mcp.portal import Portal
from testes.test_portal import adb, usar  # noqa: F401


def bateria(ligado: str, nivel: int = 50) -> str:
    return (
        f"  AC powered: false\n  USB powered: {ligado}\n  Wireless powered: false\n  Max charging current: 1500000\n"
        f"  Max charging voltage: 5000000\n  level: {nivel}\n  voltage: 3900\n  temperature: 300\n"
    )


def responder(adb, monkeypatch, respostas):  # noqa: F811
    """Cada comando devolve o valor dado; lista = um por chamada, repetindo o ultimo."""
    antes = adb.responde

    def responde(serie, args):
        if args[0] == "shell" and args[1] in respostas:
            r = respostas[args[1]]
            if isinstance(r, list):
                r = r.pop(0) if len(r) > 1 else r[0]
            if isinstance(r, Exception):
                raise r
            return r
        return antes(serie, args)

    monkeypatch.setattr(adb, "responde", responde)


def test_cabo_conta_as_quedas(adb, monkeypatch):  # noqa: F811
    responder(adb, monkeypatch, {"dumpsys battery": [bateria("true"), bateria("false"), bateria("true"), bateria("false"), bateria("true", 51)]})
    erro, texto = usar(Portal(), "testar_cabo", segundos=10)
    assert not erro, texto
    assert "caiu 2x" in texto and "50% no inicio, 51% no fim" in texto and "7.5 a 7.5 W" in texto
    assert "cabo do PC" in texto


def test_cabo_sem_carregador(adb, monkeypatch):  # noqa: F811
    responder(adb, monkeypatch, {"dumpsys battery": bateria("false")})
    erro, texto = usar(Portal(), "testar_cabo", segundos=5)
    assert not erro and "Carregador desligado" in texto and "W." not in texto


def test_cabo_do_pc_que_cai_explica_o_que_fazer(adb, monkeypatch):  # noqa: F811
    portal = Portal()

    def cair():
        adb.aparelhos = []
        return DeviceError("device offline")

    antes = adb.responde

    def responde(serie, args):
        if args == ("shell", "dumpsys battery"):
            raise cair()
        return antes(serie, args)

    monkeypatch.setattr(adb, "responde", responde)
    erro, texto = usar(portal, "testar_cabo", segundos=5)
    assert erro and "Wi-Fi" in texto and "abcd1234" not in texto


def test_cabo_recusa_tempo_fora_da_faixa(adb):  # noqa: F811
    assert usar(Portal(), "testar_cabo", segundos=600)[0]
    assert ("shell", "dumpsys battery") not in adb.feito


def test_leitura_de_carga_sem_bateria():
    with pytest.raises(ValueError):
        leitura.carga("nada")


def test_tamanhos_das_pastas(adb, monkeypatch):  # noqa: F811
    comando = guarda.tamanhos("/sdcard/Meus Jogos")
    responder(adb, monkeypatch, {comando: "2048\t/sdcard/Meus Jogos/a\n3145728\t/sdcard/Meus Jogos/grande\n12\t/sdcard/Meus Jogos/b\n4194304\t/sdcard/Meus Jogos\n"})
    erro, texto = usar(Portal(), "ver_pasta", pasta="/sdcard/Meus Jogos/", tamanhos=True)
    assert not erro, texto
    assert texto.splitlines() == ["Total: 4.0 GB (arquivos soltos entram aqui)", "grande/  3.0 GB", "a/  2.0 MB", "b/  12 KB"]


@pytest.mark.parametrize("pasta", ["/sdcard", "/sdcard/PSP", "/sdcard/nome com 'aspas' e ;"])
def test_trava_aceita_du_dentro_do_sdcard(pasta):
    guarda.conferir(("shell", guarda.tamanhos(pasta)))


@pytest.mark.parametrize(
    "comando",
    [
        "du -k -d 1 -- /data",
        "du -k -d 1 -- /sdcard/../data",
        "du -k -d 1 -- /sdcard; id",
        "du -k -d 1 -- /sdcard /data",
        "du -k -d 9 -- /sdcard",
        "du -a -d 1 -- /sdcard",
        "du /sdcard",
    ],
)
def test_trava_recusa_outro_du(comando):
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", comando))


def test_ping_no_ps5_sem_mostrar_o_ip(adb, monkeypatch):  # noqa: F811
    monkeypatch.setattr(ps5, "endereco", lambda: "192.168.0.77")
    responder(adb, monkeypatch, {
        "ip route get 192.168.0.77": "192.168.0.77 dev wlan0\n",
        "ping -c 10 -i 0.2 -W 1 192.168.0.77": "10 packets, 0% packet loss\nrtt = 1.0/2.0/3.0/0.5 ms\n",
    })  # fmt: skip
    erro, texto = usar(Portal(), "testar_rede", ip="PS5")
    assert not erro and "Ate o PS5: media 2 ms" in texto and "192.168" not in texto


def test_ping_no_ps5_que_nao_responde(adb, monkeypatch):  # noqa: F811
    monkeypatch.setattr(ps5, "endereco", lambda: None)
    erro, texto = usar(Portal(), "testar_rede", ip="ps5")
    assert erro and "nenhum PS5" in texto
    assert not [a for a in adb.feito if a[-1].startswith("ping ")]


def test_le_brilho_e_tempo_de_tela_sem_mudar(adb, monkeypatch):  # noqa: F811
    responder(adb, monkeypatch, {"settings get system screen_brightness": "128\n", "settings get system screen_off_timeout": "900000\n"})
    assert usar(Portal(), "brilho") == (False, "Brilho em 50%")
    assert usar(Portal(), "tempo_de_tela") == (False, "A tela apaga depois de 15 min sem uso")
    assert not [a for a in adb.feito if a[0] == "shell" and a[1].startswith("settings put")]


def test_brilho_desconhecido_vira_erro(adb):  # noqa: F811
    assert usar(Portal(), "brilho")[0]


@pytest.fixture
def longe(adb, monkeypatch):  # noqa: F811
    respostas = {
        guarda.ESTADO: f"; echo {guarda.SEPARADOR}; ".join(guarda.CONSULTAS),
    }
    estado = [
        "  level: 80\n  status: 2\n", "Temperature{mValue=40.0, mType=0, mName=CPU0, mStatus=0}", "Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/x 7000000 1 6000000 15% /s\n",
        'Wifi is connected to "x"\nRSSI: -45, Link speed: 433Mbps, Frequency: 5180MHz, IP: /192.168.0.18', "", "", "0", "",
    ]  # fmt: skip
    respostas[guarda.ESTADO] = f"\n{guarda.SEPARADOR}\n".join(estado)
    respostas["settings get system screen_off_timeout"] = "600000\n"
    respostas["ip route show table all"] = "default via 192.168.0.1 dev wlan0\n"
    respostas["ip route get 192.168.0.1"] = "192.168.0.1 dev wlan0\n"
    respostas["ping -c 10 -i 0.2 -W 1 192.168.0.1"] = "10 packets, 0% packet loss\nrtt = 1.0/2.0/3.0/0.5 ms\n"
    responder(adb, monkeypatch, respostas)
    adb.respostas = respostas
    return adb


def test_fora_de_casa_mostra_o_que_falta(longe):
    erro, texto = usar(Portal(), "pronto_para_jogar", fora_de_casa=True)
    assert not erro, texto
    assert "nenhum app de Remote Play" in texto and "Tailscale nao instalado" in texto and "subnet router" in texto


def test_fora_de_casa_com_app_e_tailscale(longe):
    longe.apps |= {"com.metallic.chiaki", "com.tailscale.ipn"}
    longe.respostas[guarda.REDE_TAILSCALE] = "    inet 100.101.102.103/32 scope global tun0\n"
    erro, texto = usar(Portal(), "pronto_para_jogar", fora_de_casa=True)
    assert not erro, texto
    assert texto.startswith("Pronto para jogar\n") and "Teste antes de sair" in texto and "100.101" not in texto


def test_fora_de_casa_tailscale_desligado(longe):
    longe.apps |= {"com.metallic.chiaki", "com.tailscale.ipn"}
    erro, texto = usar(Portal(), "pronto_para_jogar", fora_de_casa=True)
    assert not erro and "Tailscale desligado" in texto


def test_sem_fora_de_casa_nada_muda(longe):
    assert usar(Portal(), "pronto_para_jogar") == (False, "Pronto para jogar")
