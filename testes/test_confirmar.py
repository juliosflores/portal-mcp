import subprocess
from types import SimpleNamespace

import pytest

from portal_mcp import confirmar


@pytest.mark.parametrize("saida,retorno,ok", [(b"SIM", 0, True), (b"", 0, False), (b"SIM", 1, False), (b"sim", 0, False)])
def test_resposta_exata(monkeypatch, saida, retorno, ok):
    def rodar(cmd, **kw):
        assert cmd[1] == "-I" and kw["timeout"] == 60 and kw["input"].decode() == "Ação"
        return subprocess.CompletedProcess(cmd, retorno, stdout=saida)

    monkeypatch.setattr(confirmar.sys, "platform", "win32")
    monkeypatch.setattr(subprocess, "CREATE_NO_WINDOW", 0, raising=False)
    monkeypatch.setattr(subprocess, "run", rodar)
    assert confirmar.perguntar("Ação") is ok


@pytest.mark.parametrize("erro", [OSError(), subprocess.TimeoutExpired("janela", 60)])
def test_sem_janela_nao_autoriza(monkeypatch, erro):
    def falhar(*args, **kwargs):
        raise erro

    monkeypatch.setattr(confirmar.sys, "platform", "win32")
    monkeypatch.setattr(subprocess, "CREATE_NO_WINDOW", 0, raising=False)
    monkeypatch.setattr(subprocess, "run", falhar)
    assert not confirmar.perguntar("Teste")


@pytest.mark.parametrize("botao", [0, 2, 6, 7])
def test_janela_so_aceita_sim(monkeypatch, botao):
    def mostrar(pai, texto, titulo, flags):
        assert flags & 0xF00 == 0x100 and "Reiniciar" in texto
        return botao

    dll = SimpleNamespace(user32=SimpleNamespace(MessageBoxW=mostrar))
    monkeypatch.setattr(confirmar.ctypes, "windll", dll, raising=False)
    assert confirmar.janela("Reiniciar") is (botao == 6)
