import pytest

from portal_mcp import leitura

# Copiado do Portal em 31/12/2026 (camada da interface) e mais uma camada de video no mesmo formato.
SF = """
  - Output Layer 0xb4000073a4a36490(com.crunchyroll.crunchyroid/com.crunchyroll.Tela#483)
      forceClientComposition=false clearClientTarget=false displayFrame=[0 0 1080 1920] sourceCrop=[0.000000 0.000000 1080.000000 1920.000000] bufferTransform=0 (0) dataspace=V0_SRGB (142671872)
"""  # noqa: E501
VIDEO = """  - Output Layer 0xb4000073a4a36491(SurfaceView[com.crunchyroll.crunchyroid/com.crunchyroll.Player](BLAST)#490)
      forceClientComposition=false clearClientTarget=false displayFrame=[0 0 1080 1920] sourceCrop=[0.000000 0.000000 854.000000 480.000000] bufferTransform=ROT_90 (4) dataspace=BT709 (1)
"""  # noqa: E501


def test_video_e_o_tamanho_do_quadro_e_nao_o_da_tela():
    [v] = leitura.videos(SF + VIDEO)
    assert (v.largura, v.altura, v.tela_largura, v.tela_altura) == (854, 480, 1920, 1080)


def test_menu_na_tela_nao_e_confundido_com_video():
    assert leitura.videos(SF) == []


def test_bateria():
    texto = "  AC powered: false\n  USB powered: true\n  status: 2\n  level: 57\n  temperature: 333\n"
    assert leitura.bateria(texto) == {"nivel": 57, "situacao": "carregando", "temperatura": 33.3, "saude": None, "cabo": True}
    with pytest.raises(ValueError):
        leitura.bateria("")


def test_temperatura_usa_a_leitura_atual_e_a_cpu_mais_quente():
    def t(valor, nome):
        return f"\tTemperature{{mValue={valor}, mType=0, mName={nome}, mStatus=0}}\n"

    texto = "Cached temperatures:\n" + t(61.9, "CPU1") + "Current temperatures from HAL:\n"
    texto += t(45.9, "CPU6") + t(47.1, "CPU2") + t(0.0, "CPU7") + t(44.8, "GPU") + t(33.3, "battery")
    assert leitura.temperaturas(texto) == {"CPU": 47.1, "GPU": 44.8, "bateria": 33.3}


def test_espaco_e_wifi():
    df = "Filesystem     1K-blocks    Used Available Use% Mounted on\n/dev/fuse        6610792 3645520   2834200  57% /storage/emulated\n"
    assert leitura.espaco(df) == {"total_gb": 6.3, "livre_gb": 2.7}
    w = leitura.wifi('Wifi is connected to "Casa"\nIP: /192.168.0.18, RSSI: -43, Link speed: 433Mbps, Frequency: 5500MHz,')
    assert (w["rede"], w["ip"], w["sinal_dbm"], w["faixa"]) == ("Casa", "192.168.0.18", -43, "5 GHz")
    assert leitura.wifi("Wifi is disabled") is None


def test_menu_e_app_na_frente():
    texto = "  Activity #5:\n    priority=0 isDefault=true\n    com.google.android.youtube/.app.honeycomb.Shell$HomeActivity\n"
    assert leitura.apps_do_menu(texto) == {
        "com.google.android.youtube": "com.google.android.youtube/.app.honeycomb.Shell$HomeActivity"
    }
    assert leitura.app_na_frente("  mCurrentFocus=Window{16d84fd u0 com.a.b/com.a.b.Tela}") == "com.a.b"
    assert leitura.app_na_frente("  mCurrentFocus=null") is None


def test_relatorio_video_muda_e_ignora_sobreposicao():
    [v] = leitura.videos(VIDEO)
    maior = leitura.Video(v.camada, 1280, 720, 1920, 1080)
    outro = leitura.Video("SurfaceView[com.outro/.Tela]", 4000, 3000, 100, 80)
    r = leitura.relatorio_video([(0, [v, outro]), (1, [v]), (2, [maior]), (3, [])], "com.crunchyroll.crunchyroid")
    assert "3/4" in r and "Menor: 854x480" in r and "Maior: 1280x720" in r
    assert "4000" not in r and "1.0s:" not in r and "ampliada" in r


def test_video_sem_identificacao_ou_multiplas_camadas():
    [v] = leitura.videos(VIDEO)
    r = leitura.relatorio_video([(0, [v, v])], "com.crunchyroll.crunchyroid")
    assert "simultâneas" in r and "Menor" not in r
    assert "TextureView" in leitura.relatorio_video([(0, [v])], None)


def test_espaco_sem_saida():
    with pytest.raises(ValueError):
        leitura.espaco("")
