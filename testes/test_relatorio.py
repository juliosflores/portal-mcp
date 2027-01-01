"""O relatorio de teste vai para uma issue publica: nenhum dado pessoal pode passar. Tudo com adb de mentira."""

import struct

import pytest

from android_pilot.device import DeviceError
from portal_mcp import guarda, relatorio
from portal_mcp.portal import Portal
from testes.test_portal import CABO, MDNS, adb, usar  # noqa: F401

# Cada um aparece em alguma resposta de mentira. Nenhum pode chegar ao relatorio.
PESSOAIS = (
    "abcd1234", "192.168.0.18", "192.168.0.1", "100.101.102.103", "CasaDoFulano", "fulano@exemplo.com", "Fone do Fulano",
    "AA:BB:CC:DD:EE:FF", "holerite-fulano", "org.banco.segredo", "Conta de Fulano",
)  # fmt: skip
SUJEIRA = " ".join(PESSOAIS)
PNG = b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", 1920, 1080)


@pytest.fixture
def cheio(adb, monkeypatch):  # noqa: F811
    """Um Portal em que toda resposta traz dado pessoal junto do dado util."""
    adb.apps |= {"org.banco.segredo", guarda.PAINEL}
    adb.arquivos.add("/sdcard/Download/holerite-fulano.pdf")
    adb.tela = f'<hierarchy><node package="com.kyozx.portalhome" text="{SUJEIRA}"/></hierarchy>'
    adb.props |= {
        "ro.product.model": "PlayStation Portal",
        "ro.build.version.release": "15",
        "ro.build.version.security_patch": "2026-11-01",
    }
    antes = adb.responde
    respostas = {
        "dumpsys battery": f"  AC powered: true\n  status: 2\n  health: 2\n  level: 74\n  temperature: 301\n  {SUJEIRA}\n",
        "dumpsys thermalservice": f"Temperature{{mValue=41.5, mType=0, mName=CPU0, mStatus=0}} {SUJEIRA}\n",
        "cmd wifi status": (
            'Wifi is connected to "CasaDoFulano"\nIP: /192.168.0.18, RSSI: -45, Link speed: 433Mbps, Frequency: 5180MHz, '
            f"{SUJEIRA}\n"
        ),
        "ip route show table all": f"default via 192.168.0.1 dev wlan0 {SUJEIRA}\n",
        "ip route get 192.168.0.1": f"192.168.0.1 dev wlan0 src 192.168.0.18 {SUJEIRA}\n",
        "ping -c 10 -i 0.2 -W 1 192.168.0.1": (
            f"{SUJEIRA}\n10 packets transmitted, 10 received, 0% packet loss\nrtt min/avg/max/mdev = 1.0/4.0/9.0/2.0 ms\n"
        ),
        "dumpsys package com.qhen": f"Packages:\n    codePath=/data/app/{SUJEIRA}\n    versionName=1.2.3\n",
        guarda.CONTROLES: f"  vendor=0x054c product=0x0ce6 uniqueId={SUJEIRA}\n",
        "cmd input help": "keyevent [--duration] keycombination " + SUJEIRA,
        guarda.BLUETOOTH: "  enabled: true\n  AA:BB:CC:DD:EE:FF [ DUAL ] Fone do Fulano (Connected)\n",
        guarda.VOLUME + "--get": f"volume is 9 in range [0..15] {SUJEIRA}\n",
        "settings get system screen_brightness": "128\n",
        "settings get system screen_off_timeout": "300000\n",
        "dumpsys SurfaceFlinger": SUJEIRA,
        guarda.ERROS: (
            "01-01 03:10:00.000  1  1 E AndroidRuntime: Process: org.banco.segredo\n"
            f"01-01 03:10:00.000  1  1 E AndroidRuntime: java.lang.IllegalStateException: {SUJEIRA}\n"
        ),
        guarda.CANAL["teste"]: "Result: Bundle[{portal=OK_1.0.0}]\n",
    }

    def responde(serie, args):
        if args[0] == "shell" and args[1] in respostas:
            return respostas[args[1]]
        return antes(serie, args)

    monkeypatch.setattr(adb, "responde", responde)
    monkeypatch.setattr(Portal, "screenshot", lambda self: PNG)
    adb.respostas = respostas
    return adb


def test_relatorio_completo_sem_dado_pessoal(cheio):
    erro, texto = usar(Portal(), "diagnostico", relatorio=True)
    assert not erro, texto
    assert not [p for p in PESSOAIS if p.casefold() in texto.casefold()]
    for esperado in (
        "Portal MCP app: 1.0.0", "Android: 15 (security patch 2026-11-01)", "Q-HEN app: 1.2.3", "Connection: USB cable",
        "| Battery | pass | 74% |", "5 GHz, channel 36, -45 dBm, 433 Mbps", "average 4 ms, worst 9 ms", "1920x1080",
        "054c:0ce6", "on, 1 connected", "| Apps closed by error since boot | pass | 1 |", "0 failed", "- [ ] Rumble",
    ):  # fmt: skip
        assert esperado in texto


def test_so_le_o_portal(cheio):
    usar(Portal(), "diagnostico", relatorio=True)
    comandos = [a[1] for a in cheio.feito if a[0] == "shell"]
    assert not [c for c in comandos if c.startswith(("input ", "am ", "settings put", "cmd statusbar", "mkdir", "mv "))]
    assert not [a for a in cheio.feito if a[0] in ("push", "pull", "install", "uninstall", "reboot")]


def test_erro_vira_falha_sem_a_mensagem(cheio, monkeypatch):
    antes = cheio.responde

    def responde(serie, args):
        if args[0] == "shell" and args[1] in ("dumpsys battery", "dumpsys package com.qhen", guarda.BLUETOOTH, guarda.LER_TELA):
            raise DeviceError(f"falhou: {SUJEIRA}")
        return antes(serie, args)

    monkeypatch.setattr(cheio, "responde", responde)
    erro, texto = usar(Portal(), "diagnostico", relatorio=True)
    assert not erro, texto
    assert not [p for p in PESSOAIS if p.casefold() in texto.casefold()]
    for nome in ("Battery", "Bluetooth", "Screen text"):
        assert f"| {nome} | **FAIL** | could not read |" in texto
    assert "Q-HEN app: could not read" in texto and "3 failed" in texto


@pytest.mark.parametrize("valor", ["CasaDoFulano", "15 fulano@exemplo.com", "192.168.0.18", "1.2.3.4.5"])
def test_valor_fora_do_formato_nao_passa(cheio, valor):
    for nome in ("ro.product.model", "ro.build.version.release", "ro.build.version.security_patch"):
        cheio.props[nome] = valor
    cheio.respostas["dumpsys package com.qhen"] = f"    versionName={valor}\n"
    erro, texto = usar(Portal(), "diagnostico", relatorio=True)
    assert not erro, texto
    assert valor not in texto and "Android: not reported" in texto and "Q-HEN app: not reported" in texto


def test_portal_nao_encontrado_ainda_gera_relatorio_sem_dado(adb):  # noqa: F811
    adb.aparelhos = []
    adb.mdns = MDNS.replace("abcd1234", "outro")
    erro, texto = usar(Portal(), "diagnostico", relatorio=True)
    assert not erro, texto
    assert "Connection: FAILED" in texto and "abcd1234" not in texto and "192.168" not in texto


def test_pausa_do_dono_para_o_relatorio(cheio):
    cheio.respostas[guarda.CANAL["teste"]] = "Result: Bundle[{portal=PAUSA}]"
    cheio.resposta = "Result: Bundle[{portal=PAUSA}]"
    erro, texto = usar(Portal(), "diagnostico", relatorio=True)
    assert erro and "paus" in texto.lower() and "|" not in texto


def test_versao_do_qhen_so_pelo_texto_exato(adb):  # noqa: F811
    guarda.conferir(("shell", relatorio.VERSAO_QHEN))
    for comando in ("dumpsys package", "dumpsys package org.banco.segredo", relatorio.VERSAO_QHEN + "; id"):
        with pytest.raises(guarda.Bloqueado):
            guarda.conferir(("shell", comando))
    assert adb.aparelhos == [CABO]
