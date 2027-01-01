"""A janela sem aparelho, internet ou Claude: cada tela leva a seguinte e falha vira texto."""

import subprocess
import sys
import time
import tkinter as tk
import tkinter.font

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
    monkeypatch.setattr(instalar, "RAIZ", tmp_path)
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
    ate(janela, lambda: janela.titulo["text"] == "Instalar o app no Portal")
    assert janela.estado["text"] == "PlayStation Portal encontrado."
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


def test_sem_portal_nao_ha_botao_para_seguir(janela, monkeypatch):
    monkeypatch.setattr(j, "olhar_usb", lambda: "permitir")
    janela.portal()
    ate(janela, lambda: "Permitir" in janela.estado["text"])
    assert not janela.botoes.winfo_children()


def test_erro_inesperado_nao_some(janela, monkeypatch):
    def quebra(_):
        raise RuntimeError("segredo")

    monkeypatch.setattr(instalar, "instalar_app", quebra)
    janela.app()
    clicar(janela, "Instalar o app")
    ate(janela, lambda: "RuntimeError" in janela.estado["text"])
    assert "segredo" not in janela.estado["text"] and "tente de novo" in janela.estado["text"]


def test_nada_de_comando_perigoso():
    for arquivo in ("instalar.py", "janela_instalar.py", "Instalar.cmd"):
        texto = (j.RAIZ / arquivo).read_text("utf-8").lower()
        for ruim in ("kill-server", "fastboot", "adb root", "executionpolicy"):
            assert ruim not in texto


def test_cadastro_que_falha_deixa_tentar_de_novo(janela, monkeypatch):
    def falha(_):
        raise j.configurar.Falta("não confere", "no match")

    monkeypatch.setattr(j, "olhar_usb", lambda: "pronto")
    monkeypatch.setattr(j.configurar, "vincular", falha)
    janela.portal()
    ate(janela, lambda: janela.estado["text"] == "não confere")
    monkeypatch.setattr(j.configurar, "vincular", lambda _: None)
    clicar(janela, "Tentar de novo")
    ate(janela, lambda: janela.titulo["text"] == "Instalar o app no Portal")


@pytest.mark.parametrize(("trabalhando", "resposta", "fecha"), [(False, None, True), (True, False, False), (True, True, True)])
def test_fechar_no_meio_pergunta(janela, monkeypatch, trabalhando, resposta, fecha):
    fechou, perguntas = [], []
    monkeypatch.setattr(janela.raiz, "destroy", lambda: fechou.append(1))
    monkeypatch.setattr(j, "_caixa_do_windows", lambda texto, sim: perguntas.append(sim) or resposta)
    janela.ocupado = trabalhando
    janela.fechar()
    assert bool(fechou) is fecha and perguntas == ([False] if trabalhando else [])
    monkeypatch.undo()


def test_erro_numa_tela_nao_deixa_a_janela_surda(janela, monkeypatch):
    monkeypatch.setattr(janela.raiz, "report_callback_exception", lambda *_: None)
    janela.fazer(lambda: 1, lambda *_: 1 / 0)
    ate(janela, lambda: janela.fila.empty())
    visto = []
    janela.fazer(lambda: 2, lambda r, _: visto.append(r))
    ate(janela, lambda: visto == [2])


@pytest.mark.parametrize("escala", [1, 1.25, 1.5, 2])
@pytest.mark.parametrize("portugues", [True, False])
def test_nada_cortado_com_a_tela_ampliada(monkeypatch, tmp_path, escala, portugues):
    monkeypatch.setattr(instalar, "PORTUGUES", portugues)
    monkeypatch.setattr(j, "olhar_usb", lambda: "vazio")
    monkeypatch.setattr(instalar, "adb_pronto", lambda: False)
    monkeypatch.delenv("PORTAL_SERIE", raising=False)
    try:
        raiz = tk.Tk()
    except tk.TclError:
        pytest.skip("sem tela")
    raiz.withdraw()
    raiz.tk.call("tk", "scaling", escala * 96 / 72)
    w = j.Janela(raiz)
    monkeypatch.setattr(j, "RAIZ", tmp_path)
    monkeypatch.setattr(instalar, "RAIZ", tmp_path)
    w.com_claude.set(True)
    for tela in (w.inicio, w.adb, w.portal, w.app, w.claude, w.fim):
        tela()
        raiz.update_idletasks()
        pedido = sum(c.winfo_reqheight() + 2 * raiz.winfo_pixels("4p") for c in w.corpo.winfo_children())
        assert pedido <= raiz.winfo_pixels(w.corpo["height"]), tela.__name__
        assert w.botoes.winfo_reqwidth() <= raiz.winfo_pixels(f"{j.LARGO}p"), tela.__name__
    linha = tkinter.font.Font(root=raiz, font=w.estado["font"]).metrics("linespace")
    for texto in instalar.faltas().values():
        w.estado.config(text=texto, height=0)
        assert w.estado.winfo_reqheight() <= 4 * linha + 8, texto
    raiz.destroy()


def test_programas_chamados_pela_janela_nao_abrem_console():
    codigo = "import ctypes; print(bool(ctypes.windll.kernel32.GetConsoleWindow()))"
    with j._SemJanelaPreta([sys.executable, "-c", codigo], stdout=subprocess.PIPE, text=True) as p:
        assert p.communicate()[0].strip() == "False"


def test_enter_vale_para_cada_botao(janela):
    """Sem mandar tecla de verdade: ela iria para a janela que estiver na frente no PC."""
    janela.tela("x")
    for b in (janela.botao("principal", print), janela.botao("outro", print, False)):
        assert "<Key-Return>" in b.bind()
    assert "<Key-Return>" in janela.raiz.bind()
