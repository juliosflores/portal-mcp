"""O instalador com tudo de mentira: nao toca no Claude, no winget, na internet nem em aparelho."""

import io
from types import SimpleNamespace

import pytest

import instalar


@pytest.fixture
def pc(monkeypatch, tmp_path):
    chamadas = []
    estado = SimpleNamespace(chamadas=chamadas, get=(1, ""), pasta=tmp_path)

    def rodar(args, **_):
        chamadas.append(list(args))
        codigo, saida = estado.get if "get" in args else (0, "")
        return SimpleNamespace(returncode=codigo, stdout=saida)

    monkeypatch.setattr(instalar.subprocess, "run", rodar)
    monkeypatch.setattr(instalar.shutil, "which", lambda n: f"C:/x/{n}")
    monkeypatch.setattr(instalar, "achar_adb", lambda: "adb")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    monkeypatch.delenv("PORTAL_SERIE", raising=False)
    return estado


def test_registra_e_copia_a_skill(pc):
    assert instalar.main(["--so-windows", "--sim"]) == 0
    assert pc.chamadas[-1][1:7] == ["mcp", "add", "-s", "user", "portal", "--"]
    assert (pc.pasta / "claude/skills/usar-portal/SKILL.md").read_bytes() == instalar.SKILL.read_bytes()


def test_rodar_de_novo_nao_registra_duas_vezes(pc):
    pc.get = (0, f"Args: {instalar.RAIZ / 'iniciar.py'}")
    assert instalar.main(["--so-windows"]) == 0
    assert len(pc.chamadas) == 1


def test_mesma_pasta_por_outro_caminho(tmp_path, monkeypatch):
    (tmp_path / "a").mkdir()
    (tmp_path / "a/iniciar.py").touch()
    monkeypatch.setattr(instalar, "RAIZ", tmp_path / "a")
    assert instalar._desta_pasta(f"  Args: {tmp_path}/a/../a/iniciar.py\n")
    assert not instalar._desta_pasta(f"  Args: {tmp_path}/b/iniciar.py\n")


def test_nao_troca_servidor_de_outra_pasta(pc, capsys, monkeypatch):
    monkeypatch.setattr(instalar, "PORTUGUES", True)
    pc.get = (0, "Args: D:/outro/iniciar.py")
    assert instalar.main(["--so-windows", "--sim"]) == 1
    assert len(pc.chamadas) == 1 and "[falta]" in capsys.readouterr().out


def test_fala_no_idioma_do_windows(monkeypatch):
    monkeypatch.setattr(instalar, "PORTUGUES", False)
    assert instalar.fala("sim", "yes") == "yes"
    monkeypatch.setattr("builtins.input", lambda _: "y")
    assert instalar.perguntar("Install?", False)


def test_sem_teclado_a_resposta_e_nao(monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert not instalar.perguntar("Instalar?", False)


def test_skill_diferente_so_troca_com_sim(pc, monkeypatch):
    destino = pc.pasta / "claude/skills/usar-portal/SKILL.md"
    destino.parent.mkdir(parents=True)
    destino.write_text("minha")
    monkeypatch.setattr("builtins.input", lambda _: "")
    instalar.copiar_skill(False)
    assert destino.read_text() == "minha"


def test_apk_adulterado_e_recusado(monkeypatch, tmp_path):
    monkeypatch.setattr(instalar, "RAIZ", tmp_path)
    monkeypatch.setattr(instalar.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"outro arquivo"))
    assert instalar.achar_apk(True) is None
    assert not list(tmp_path.rglob("*.apk"))


def test_app_nao_instalado_termina_em_falta(pc, monkeypatch, tmp_path):
    async def recusado(_):
        return False, "recusado na janela"

    monkeypatch.setenv("PORTAL_SERIE", "abcd1234")
    monkeypatch.setattr(instalar, "achar_apk", lambda _: tmp_path / "a.apk")
    monkeypatch.setattr(instalar, "_mandar", recusado)
    assert instalar.main(["--so-portal", "--sim"]) == 1


def test_adb_adulterado_e_recusado(pc, monkeypatch, tmp_path):
    monkeypatch.setattr(instalar, "RAIZ", tmp_path)
    monkeypatch.setattr(instalar, "outro_adb", lambda: False)
    monkeypatch.setattr(instalar, "adb_pronto", lambda: False)
    monkeypatch.setattr(instalar.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"outro arquivo"))
    assert not instalar.preparar_adb(True)
    assert not (tmp_path / "ferramentas").exists()


@pytest.mark.parametrize(("resposta", "outro"), [(b"OKAY00040029", False), (b"OKAY00040028", True), (b"HTTP/1.1 400", True)])
def test_para_se_ha_um_adb_de_outra_versao(monkeypatch, resposta, outro):
    import contextlib

    pedidos = []
    falso = SimpleNamespace(settimeout=lambda _: None, sendall=pedidos.append, makefile=lambda _: io.BytesIO(resposta))
    monkeypatch.setattr(instalar.socket, "create_connection", lambda *a, **k: contextlib.nullcontext(falso))
    assert instalar.outro_adb() is outro
    assert pedidos == [b"000chost:version"]  # so pergunta a versao; nunca manda fechar


def test_sem_adb_aberto_segue(monkeypatch):
    def recusa(*a, **k):
        raise ConnectionRefusedError

    monkeypatch.setattr(instalar.socket, "create_connection", recusa)
    assert not instalar.outro_adb()
