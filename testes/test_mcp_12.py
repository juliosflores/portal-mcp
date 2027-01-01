"""Midia, motivo do fechamento, arrastar, pasta inteira e copia com data. Tudo com adb de mentira."""

import pytest

from android_pilot.device import DeviceError
from portal_mcp import guarda, leitura
from portal_mcp.portal import Portal
from testes.test_portal import adb, usar  # noqa: F401

DF = "Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/x 7000000 1000000 {} 20% /storage/emulated\n"
SAIDAS = """ACTIVITY MANAGER PROCESS EXIT INFO (dumpsys activity exit-info)
  package: org.jogo
    Historical Process Exit for uid=10123
        ApplicationExitInfo #0:
          timestamp=2027-01-01 02:10:00.123 pid=1 realUid=10123
          process=org.jogo reason=3 (LOW_MEMORY) subreason=0 (UNKNOWN) status=0
          importance=100 pss=0.00 rss=812MB description=segredo@exemplo.com state=empty trace=null
        ApplicationExitInfo #1:
          timestamp=2027-01-01 03:10:00.123 pid=2 realUid=10123
          process=org.jogo reason=6 (ANR) subreason=0 (UNKNOWN) status=0
          importance=100 pss=0.00 rss=0.00 description=x state=empty trace=null
"""


@pytest.fixture
def com_disco(adb, monkeypatch):  # noqa: F811
    antes = adb.responde
    adb.livre = 5000000

    def responde(serie, args):
        return DF.format(adb.livre) if args[0] == "shell" and args[1].startswith("df -k") else antes(serie, args)

    monkeypatch.setattr(adb, "responde", responde)
    return adb


def test_saidas_em_ordem_e_sem_a_mensagem():
    assert leitura.saidas(SAIDAS) == [
        ("2027-01-01 03:10", "travou e parou de responder", None), ("2027-01-01 02:10", "faltou memoria", 812)
    ]  # fmt: skip
    assert leitura.saidas("") == []


@pytest.mark.parametrize("comando", ["cmd media_session dispatch stop", "cmd media_session dispatch pause; id",
                                     "dumpsys activity exit-info", "dumpsys activity exit-info a.b; id", "dumpsys activity a.b"])  # fmt: skip
def test_trava_recusa_o_que_sobra(comando):
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", comando))


@pytest.mark.parametrize("comando", ["disable-user --user 0", "uninstall --user 0", "disable", "suspend", "clear"])
def test_nunca_desliga_o_app_que_trava_no_logo(comando):
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", f"pm {comando} com.playstation.qlite.qmaster"))


def test_midia_nao_le_a_tela_mas_respeita_a_pausa(adb):  # noqa: F811
    erro, _ = usar(Portal(), "midia", acao="pausar")
    assert not erro and ("shell", guarda.MIDIA["pausar"]) in adb.feito
    assert ("shell", guarda.LER_TELA) not in adb.feito
    adb.apps.add(guarda.PAINEL)
    adb.resposta = "Result: Bundle[{portal=PAUSA}]"
    adb.feito.clear()
    erro, _ = usar(Portal(), "midia", acao="pausar")
    assert erro and ("shell", guarda.MIDIA["pausar"]) not in adb.feito


def test_arrastar_confere_o_app_e_a_tela(adb):  # noqa: F811
    certo = {"x1": 60, "y1": 600, "x2": 600, "y2": 600}
    assert usar(Portal(), "arrastar", **certo, app_esperado="org.outro")[0]
    assert usar(Portal(), "arrastar", **{**certo, "x2": 1152}, app_esperado=adb.frente)[0]
    assert not any("input swipe" in a[-1] for a in adb.feito)
    assert not usar(Portal(), "arrastar", **certo, app_esperado=adb.frente)[0]
    assert ("shell", "input swipe 100 1000 1000 1000 800") in adb.feito


def test_manda_pasta_inteira_e_confere_o_espaco(com_disco, tmp_path):
    jogo = tmp_path / "Jogo"
    jogo.mkdir()
    assert usar(Portal(), "enviar_arquivo", arquivo_no_pc=str(jogo))[0]
    (jogo / "a.bin").write_bytes(b"x")
    assert usar(Portal(), "enviar_arquivo", arquivo_no_pc=str(jogo), pasta="/sdcard/ROMs") == (False, "Enviado para /sdcard/ROMs/Jogo")
    com_disco.livre = 100000
    erro, texto = usar(Portal(), "enviar_arquivo", arquivo_no_pc=str(jogo), pasta="/sdcard/Outra")
    assert erro and "nao cabe" in texto
    assert sum(a[0] == "push" for a in com_disco.feito) == 1


def test_envio_que_cai_avisa_do_pedaco(com_disco, tmp_path, monkeypatch):
    (tmp_path / "a.iso").write_bytes(b"x")
    antes = com_disco.responde

    def cai(serie, args):
        if args[0] == "push":
            raise DeviceError("caiu")
        return antes(serie, args)

    monkeypatch.setattr(com_disco, "responde", cai)
    assert "pedaco" in usar(Portal(), "enviar_arquivo", arquivo_no_pc=str(tmp_path / "a.iso"))[1]


def test_copia_com_data_usa_pasta_nova(adb, tmp_path):  # noqa: F811
    erro, _ = usar(Portal(), "buscar_arquivo", caminho="/sdcard/PSP/SAVEDATA", pasta_no_pc=str(tmp_path), com_data=True)
    destino = next(a[2] for a in adb.feito if a[0] == "pull")
    assert not erro and destino.endswith("SAVEDATA") and len(list(tmp_path.iterdir())) == 1 and str(tmp_path / "SAVEDATA") != destino


def test_som_so_le():
    for comando in guarda.SOM:
        guarda.conferir(("shell", comando))
    for comando in ("settings put system master_mono 1", "dumpsys media.audio_flinger; id", "dumpsys media.audio_policy"):
        with pytest.raises(guarda.Bloqueado):
            guarda.conferir(("shell", comando))
