"""Gravar a tela e ler o Bluetooth: so os comandos fixos passam, e endereco de aparelho nunca sai."""

import pytest

from portal_mcp import guarda, leitura
from portal_mcp import portal as modulo
from portal_mcp.portal import Portal

from .test_portal import adb, usar  # noqa: F401

BT = """  enabled: true
  Bonded devices:
    XX:XX:XX:XX:AA:BB [ DUAL ][ 0x240404 ] Fone [L] da Sala (Connected)
    XX:XX:XX:XX:CC:DD [BR/EDR] Teclado
  mCodecConfig: {codecName:LDAC,mCodecType:4}
"""


@pytest.mark.parametrize("s", [2, 30])
def test_gravar_passa_na_trava(s):
    guarda.conferir(("exec-out", guarda.GRAVAR[s]))
    assert modulo._prazo(("exec-out", guarda.GRAVAR[s])) > s + 60


@pytest.mark.parametrize("comando", [
    "screenrecord /sdcard/a.mp4",
    guarda.GRAVAR[5].replace("--time-limit 5", "--time-limit 180"),
    guarda.GRAVAR[5] + "; id",
])
def test_gravar_recusa_variacao(comando):
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("exec-out", comando))
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", comando))


@pytest.mark.parametrize("volta,ok", [(b"\0\0\0\x18ftypmp42resto", True), (b"erro qualquer", False), (b"", False)])
def test_gravar_so_guarda_video_de_verdade(monkeypatch, tmp_path, volta, ok):
    monkeypatch.setattr(modulo, "RECEBIDOS", tmp_path)
    p = Portal()
    monkeypatch.setattr(p, "_adb", lambda *a: volta)
    if ok:
        assert p.gravar(3).read_bytes() == volta
    else:
        with pytest.raises(modulo.DeviceError):
            p.gravar(3)
        assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("s", [1, 31, 0])
def test_gravar_limite(adb, s):  # noqa: F811
    assert usar(Portal(), "gravar_tela", segundos=s)[0]
    assert not [a for a in adb.feito if a[0] == "exec-out"]


def test_bluetooth():
    assert leitura.bluetooth(BT) == (True, ["Fone [L] da Sala"], "LDAC")
    assert leitura.bluetooth("  enabled: false\n") == (False, [], None)


def test_bluetooth_sem_nome_nao_mostra_endereco():
    assert leitura.bluetooth("enabled: true\n  AA:BB:CC:DD:EE:FF [ LE ] (Connected)\n")[1] == ["aparelho sem nome"]


def _ping(tempos):
    return "\n".join(f"64 bytes from 192.168.0.1: icmp_seq={n} ttl=64 time={ms} ms" for n, ms in tempos)


def test_resposta_repetida_nao_vira_engasgo():
    assert leitura.engasgos(_ping([(1, 5), (1, 80), (2, 5)]), 2) == (0, 0)


def test_engasgos_conta_atraso_e_perda():
    # 3 e 4 atrasaram, 5 se perdeu, 8 atrasou sozinho
    texto = _ping([(1, 5), (2, 6), (3, 90), (4, 200.5), (6, 5), (7, 5), (8, 51), (9, 5), (10, 5)])
    quantos, maior = leitura.engasgos(texto, 10)
    assert quantos == 4 and maior == pytest.approx(0.6)
    assert leitura.engasgos(_ping([(n, 5) for n in range(1, 11)]), 10) == (0, 0)


@pytest.mark.parametrize("vezes,ok", [(10, True), (150, True), (1500, False), (15, False)])
def test_ping_so_nos_dois_tamanhos(vezes, ok):
    args = ("shell", f"ping -c {vezes} -i 0.2 -W 1 192.168.0.1")
    if ok:
        guarda.conferir(args)
    else:
        with pytest.raises(guarda.Bloqueado):
            guarda.conferir(args)


@pytest.mark.parametrize("mhz,canal,avisa", [(5180, 36, False), (5745, 149, False), (5500, 100, True), (2437, 6, True)])
def test_canal_do_wifi(mhz, canal, avisa):
    w = leitura.wifi(f'Wifi is connected to "x"\nFrequency: {mhz}MHz, RSSI: -40')
    assert w["canal"] == canal
    assert bool(leitura.conselho_wifi(w)) == avisa


def test_extra_so_quando_e_particao():
    topo = "Filesystem 1K-blocks Used Available Use% Mounted on\n"
    assert leitura.extra(topo + "/dev/block/x 2621440 0 1572864 1% /storage/emulated/0/Extra") == {"total_gb": 2.5, "livre_gb": 1.5}
    assert leitura.extra(topo + "/dev/fuse 6500000 0 2600000 60% /storage/emulated") is None


@pytest.mark.parametrize("app", ["com.playstation.qlite.qmaster", "com.google.android.youtube"])
@pytest.mark.parametrize("comando", ["pm disable", "pm disable-user --user 0", "pm hide", "pm suspend", "pm uninstall -k --user 0", "pm clear"])
def test_nunca_desativa_app(comando, app):
    # Dois donos ficaram presos no logo depois de desativar o qmaster.
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", f"{comando} {app}"))
