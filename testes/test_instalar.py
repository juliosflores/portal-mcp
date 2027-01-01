"""O instalador com tudo de mentira: nao toca no Claude, no winget, na internet nem em aparelho."""

import email.message
import hashlib
import http.client
import io
import urllib.error
import zipfile
from types import SimpleNamespace

import pytest

import configurar
import instalar
from portal_mcp import portal as portal_mcp_portal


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


def _resposta(dados, resta=0):
    r = io.BytesIO(dados)
    r.length = resta
    return r


def _levanta(erro):
    def abrir(*a, **k):
        raise erro

    return abrir


@pytest.mark.parametrize(
    ("abrir", "frase"),
    [
        (_levanta(urllib.error.URLError("sem rede")), "Confira a internet"),
        (_levanta(TimeoutError()), "Confira a internet"),
        (_levanta(http.client.IncompleteRead(b"x")), "Confira a internet"),
        (lambda *a, **k: _resposta(b"metade", 500), "Confira a internet"),
        (_levanta(urllib.error.HTTPError("u", 404, "x", email.message.Message(), None)), "mais tarde"),
        (lambda *a, **k: _resposta(b"outro arquivo"), "não confere"),
    ],
)
def test_download_que_falha_diz_o_que_fazer(monkeypatch, capsys, abrir, frase):
    monkeypatch.setattr(instalar, "PORTUGUES", True)
    monkeypatch.setattr(instalar.urllib.request, "urlopen", abrir)
    assert instalar.baixar("https://x", "0" * 64) is None
    saida = capsys.readouterr().out
    assert saida.startswith("[falta]") and frase in saida


def test_adb_interrompido_baixa_de_novo(pc, monkeypatch, tmp_path):
    """Fechar no meio nao pode deixar um adb.exe sem as DLLs: ele seria dado como pronto para sempre."""
    zip_ = io.BytesIO()
    with zipfile.ZipFile(zip_, "w") as z:
        for nome in ("adb.exe", "AdbWinApi.dll", "NOTICE.txt"):
            z.writestr(f"platform-tools/{nome}", nome)
    ordem = []
    extrair = zipfile.ZipFile._extract_member
    monkeypatch.setattr(zipfile.ZipFile, "_extract_member", lambda s, m, *a: ordem.append(str(m)) or extrair(s, m, *a))
    monkeypatch.setattr(instalar, "RAIZ", tmp_path)
    monkeypatch.setattr(instalar, "outro_adb", lambda: False)
    monkeypatch.setattr(instalar, "adb_pronto", lambda: False)
    monkeypatch.setattr(instalar, "ADB_SHA256", hashlib.sha256(zip_.getvalue()).hexdigest())
    monkeypatch.setattr(instalar.urllib.request, "urlopen", lambda *a, **k: _resposta(zip_.getvalue()))
    assert instalar.preparar_adb(True)
    assert "adb.exe" in ordem[-1] and len(ordem) == 3


@pytest.mark.parametrize("portugues", [True, False])
@pytest.mark.parametrize("situacao", ["vazio", "permitir", "offline", "outro", "dois", "adb"])
def test_terminal_diz_o_que_falta_no_cabo(pc, monkeypatch, tmp_path, capsys, situacao, portugues):
    monkeypatch.setattr(instalar, "PORTUGUES", portugues)
    monkeypatch.setattr(instalar, "RAIZ", tmp_path)
    monkeypatch.setattr(instalar, "olhar_usb", lambda: situacao)
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert not instalar.vincular()
    assert instalar.faltas()[situacao] in capsys.readouterr().out


def test_pasta_so_de_leitura_nao_culpa_o_adb(pc, monkeypatch, tmp_path, capsys):
    def negado(destino):
        raise PermissionError(13, "negado", str(destino))

    monkeypatch.setattr(instalar, "PORTUGUES", True)
    monkeypatch.setattr(instalar, "RAIZ", tmp_path)
    monkeypatch.setattr(instalar, "olhar_usb", lambda: "pronto")
    monkeypatch.setattr(configurar, "vincular", negado)
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert not instalar.vincular()
    saida = capsys.readouterr().out
    assert "Não consegui gravar" in saida and "ADB não respondeu" not in saida


def test_passo_que_quebra_nao_derruba_os_outros(pc, monkeypatch, capsys):
    monkeypatch.setattr(instalar, "preparar_adb", lambda _: 1 / 0)
    assert instalar.main(["--so-windows", "--sim"]) == 1
    assert pc.chamadas and "ZeroDivisionError" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("texto", "frase"),
    [
        ("Error executing tool instalar_apk: Ação recusada, expirada ou janela indisponível no PC.", "click Yes"),
        (portal_mcp_portal.SEM_PORTAL, "USB Hub to USB-C"),
        ("o Portal saiu da conexao no meio (x). Confira a tela antes de repetir.", "app list"),
        ("MCP pausado. Retome o acesso no painel do Portal.", "resume access"),
        ("adb: failed to install a.apk: Failure [INSTALL_FAILED_UPDATE_INCOMPATIBLE: x]", "Uninstall that app"),
        ("Failure [INSTALL_FAILED_VERSION_DOWNGRADE]", "newer version"),
        ("Failure [INSTALL_FAILED_INSUFFICIENT_STORAGE]", "out of space"),
        ("Error executing tool instalar_apk: coisa nova", "try again. Reason: coisa nova"),
    ],
)
def test_recusa_do_mcp_vira_instrucao_no_idioma_da_pessoa(monkeypatch, texto, frase):
    monkeypatch.setattr(instalar, "PORTUGUES", False)
    assert frase in instalar.explicar_recusa(texto)


def test_textos_do_mcp_que_o_instalador_reconhece_continuam_la():
    fonte = (portal_mcp_portal.RAIZ / "portal_mcp/portal.py").read_text("utf-8")
    for trecho in ("Ação recusada, expirada", "MCP pausado", "O Portal nao apareceu", "saiu da conexao"):
        assert trecho in fonte


def test_registra_o_python_comum_mesmo_pela_janela(monkeypatch, tmp_path):
    for nome in ("python.exe", "pythonw.exe"):
        (tmp_path / nome).touch()
    monkeypatch.setattr(instalar.sys, "executable", str(tmp_path / "pythonw.exe"))
    assert instalar.python_com_console() == str(tmp_path / "python.exe")


def test_claude_recem_instalado_fora_do_path(monkeypatch, tmp_path):
    monkeypatch.setattr(instalar.shutil, "which", lambda _: None)
    monkeypatch.setattr(instalar.Path, "home", lambda: tmp_path)
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert instalar.achar_claude() is None
    (tmp_path / ".local/bin").mkdir(parents=True)
    (tmp_path / ".local/bin/claude.exe").touch()
    assert instalar.achar_claude() == str(tmp_path / ".local/bin/claude.exe")
