"""A janela sem aparelho, internet ou Claude: cada tela leva a seguinte e falha vira texto."""

import time
import tkinter as tk

import pytest

import instalar
import janela_instalar as j


@pytest.fixture
def janela(monkeypatch, tmp_path):
    monkeypatch.setattr(instalar, "PORTUGUES", True)
    monkeypatch.delenv("PORTAL_SERIE", raising=False)
    monkeypatch.setattr(j, "olhar_usb", lambda: "vazio")
    try:
        raiz = tk.Tk()
    except tk.TclError:
        pytest.skip("sem tela")
    raiz.withdraw()
    w = j.Janela(raiz)
    monkeypatch.setattr(j, "RAIZ", tmp_path)
    yield w
    raiz.destroy()


def ate(w, pronto):
    fim = time.time() + 5
    while not pronto() and time.time() < fim:
        w.raiz.update()
        time.sleep(0.01)
    assert pronto()


def clicar(w, texto):
    next(b for b in w.botoes.winfo_children() if b["text"] == texto).invoke()


def test_do_inicio_ao_fim(janela, monkeypatch, tmp_path):
    monkeypatch.setattr(instalar, "adb_pronto", lambda: True)
    monkeypatch.setattr(instalar, "preparar_adb", lambda _: True)
    monkeypatch.setattr(j, "olhar_usb", lambda: "pronto")
    monkeypatch.setattr(j.configurar, "vincular", lambda p: p.write_text("x"))
    monkeypatch.setattr(instalar, "instalar_app", lambda _: True)
    monkeypatch.setattr(instalar, "registrar", lambda sim: not sim)
    janela.com_claude.set(True)
    janela.inicio()
    clicar(janela, "Começar")
    ate(janela, lambda: janela.estado["text"] == "PlayStation Portal encontrado.")
    clicar(janela, "Usar este Portal")
    ate(janela, lambda: janela.titulo["text"] == "Instalar o app no Portal")
    clicar(janela, "Instalar o app")
    ate(janela, lambda: janela.titulo["text"] == "Ligar ao Claude")
    clicar(janela, "Ligar ao Claude")
    ate(janela, lambda: janela.titulo["text"] == "Pronto")


def test_recusa_fica_na_tela_e_deixa_tentar(janela, monkeypatch):
    monkeypatch.setattr(instalar, "instalar_app", lambda _: print("[falta] App não instalado: recusado"))
    janela.app()
    clicar(janela, "Instalar o app")
    ate(janela, lambda: janela.estado["text"] == "App não instalado: recusado")
    assert janela.botoes.winfo_children()[0]["state"] == "normal"


def test_sem_portal_o_botao_fica_apagado(janela, monkeypatch):
    monkeypatch.setattr(j, "olhar_usb", lambda: "permitir")
    janela.portal()
    ate(janela, lambda: "Permitir" in janela.estado["text"])
    assert janela.botoes.winfo_children()[0]["state"] == "disabled"


def test_erro_inesperado_nao_some(janela, monkeypatch):
    def quebra(_):
        raise RuntimeError("segredo")

    monkeypatch.setattr(instalar, "instalar_app", quebra)
    janela.app()
    clicar(janela, "Instalar o app")
    ate(janela, lambda: janela.estado["text"] == "RuntimeError")


def test_nada_de_comando_perigoso():
    for arquivo in ("instalar.py", "janela_instalar.py", "Instalar.cmd"):
        texto = (instalar.RAIZ / arquivo).read_text("utf-8").lower()
        for ruim in ("kill-server", "fastboot", "adb root", "executionpolicy"):
            assert ruim not in texto
