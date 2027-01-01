from pathlib import Path

import pytest

import configurar

USB = "TESTE123 device model:PlayStation_Portal device:bengal transport_id:11"


@pytest.mark.parametrize(
    "lista",
    [
        "",
        "outro device model:Outro",
        "192.168.0.2:5555 device model:PlayStation_Portal",
        "adb-TESTE123-x._adb-tls-connect._tcp device model:PlayStation_Portal",
        USB.replace(" device ", " unauthorized "),
        USB + "\n" + USB.replace("123", "456"),
    ],
)
def test_recusa_candidato_ambiguo(lista):
    with pytest.raises(ValueError):
        configurar.candidato_usb(lista)


def test_aceita_somente_portal_usb():
    assert configurar.candidato_usb("abc device model:Celular\n" + USB) == "TESTE123"


def test_cadastro_preservado(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("PORTAL_SERIE", raising=False)
    caminho = tmp_path / "serie.txt"
    caminho.write_text("anterior")
    with pytest.raises(ValueError):
        configurar.vincular(caminho)
    assert caminho.read_text() == "anterior"


@pytest.mark.parametrize("identico", [True, False])
def test_serie_confere_antes_de_gravar(tmp_path, monkeypatch, capsys, identico):
    monkeypatch.delenv("PORTAL_SERIE", raising=False)
    monkeypatch.setattr(configurar.Portal, "_adb_geral", lambda *args: USB)
    monkeypatch.setattr(configurar.Portal, "_e_o_portal", lambda p, serie: identico)
    destino = tmp_path / "serie.txt"
    if identico:
        configurar.vincular(destino)
        assert destino.read_text().strip() == "TESTE123"
    else:
        with pytest.raises(ValueError):
            configurar.vincular(destino)
        assert not destino.exists()
    assert "TESTE123" not in capsys.readouterr().out


@pytest.mark.parametrize(
    ("lista", "falta"),
    [
        ("List of devices attached\n", "vazio"),
        ("* daemon started successfully\nList of devices attached\n", "vazio"),
        ("192.168.0.2:5555 device model:PlayStation_Portal", "vazio"),
        ("abc unauthorized usb:1-1 transport_id:3", "permitir"),
        ("abc offline transport_id:3", "offline"),
        ("abc device model:Celular", "outro"),
        ("abc device model:Celular\nTESTE123 unauthorized", "permitir"),
        (USB + "\n" + USB.replace("123", "456"), "dois"),
        ("abc device model:Celular\n" + USB, "pronto"),
    ],
)
def test_diz_o_que_falta_no_cabo(lista, falta):
    assert configurar.situacao_usb(lista) == falta
