import pytest

from portal_mcp import guarda, leitura
from portal_mcp.portal import Portal
from testes.test_portal import usar

pytest_plugins = ["testes.test_portal"]
PERIODO = 16666666
PACOTE = "org.teste.app"
JANELA = PACOTE + "/.Tela#34"
SUPERFICIE = f"SurfaceView[{PACOTE}/.Tela](BLAST)#37"


def sf(*nomes):
    return "\n".join(f"- Output Layer 0x1111({n})" for n in nomes)


def tempos(n, offset=0):
    return [i * PERIODO for i in range(1 + offset, n + 1 + offset)]


def test_seleciona_superficie_sem_confundir_app():
    texto = sf(JANELA, SUPERFICIE, "SurfaceView[org.teste.app2/.Tela]#40")
    assert leitura.camada_de_quadros(texto, PACOTE) == SUPERFICIE
    assert leitura.camada_de_quadros(texto, PACOTE, True) == JANELA
    assert leitura.camada_de_quadros(sf(JANELA), PACOTE) == JANELA


@pytest.mark.parametrize("nomes", [[], [JANELA, JANELA + "1"], [SUPERFICIE, SUPERFICIE + "1"]])
def test_nao_escolhe_camada_ambigua(nomes):
    with pytest.raises(ValueError):
        leitura.camada_de_quadros(sf(*nomes), PACOTE)


@pytest.mark.parametrize("nome", [JANELA, SUPERFICIE, "SurfaceView[org.app/org.app.Tela$A]#1"])
def test_consulta_apenas_nome_exato(nome):
    cmd = guarda.latencia(nome)
    guarda.conferir(("shell", cmd))
    for alterado in (cmd + "; reboot", cmd + " --help", cmd.replace("--latency", "--latency-clear"), cmd + "\n"):
        with pytest.raises(guarda.Bloqueado):
            guarda.conferir(("shell", alterado))


@pytest.mark.parametrize(
    "nome", ["", "x#2", "org.teste.app/.Tela#2; reboot", "org.app/.Tela#2'", "$(id)", "org.app/.Tela#1\n"]
)
def test_nome_da_camada_recusado(nome):
    with pytest.raises(guarda.Bloqueado):
        guarda.latencia(nome)


def test_tempo_apresentado_ignora_pendentes_zeros_e_duplicatas():
    base = "16666666\n0 0 0\n1 9223372036854775807 1\n4 300 1\n4 200 2\n2 200 6\n9 -1 1"
    assert leitura.tempos_apresentacao(base) == (PERIODO, [200, 300])


@pytest.mark.parametrize("texto", ["", "0\n1 2 3", "16666666\n0 0 0", "16666666\n1 23", "error"])
def test_metrica_invalida(texto):
    with pytest.raises(ValueError):
        leitura.tempos_apresentacao(texto)


def test_intervalos_e_fps_sem_contar_historico():
    dados = [(PERIODO, tempos(45)), (PERIODO, tempos(80)), (PERIODO, tempos(100, 5))]
    r = leitura.relatorio_quadros(dados, False, 1.0)
    assert "60 apresentações novas" in r and "60.0 FPS" in r and "16.7 ms" in r and "SurfaceView" in r


def test_sem_quadros_novos_nao_inventa_fps():
    r = leitura.relatorio_quadros([(PERIODO, tempos(99))] * 3, True, 2.5)
    assert "0 apresentações novas" in r and "60.0 FPS" not in r and "Janela" in r


def test_buffer_perdido():
    with pytest.raises(ValueError, match="sobrescrito"):
        leitura.relatorio_quadros([(PERIODO, tempos(120)), (PERIODO, tempos(127, 200))], False, 4)


def test_mcp_estimativa_com_intervalo_longo(adb, monkeypatch):
    p = Portal()
    adb.frente = PACOTE
    original = adb.responde
    amostras = iter([tempos(8), tempos(36) + [PERIODO * 44]])

    def responder(serie, args):
        if args == ("shell", "dumpsys SurfaceFlinger"):
            return sf(SUPERFICIE)
        if args == ("shell", guarda.latencia(SUPERFICIE)):
            return str(PERIODO) + "\n" + "\n".join(f"0 {v} 0" for v in next(amostras))
        return original(serie, args)

    monkeypatch.setattr(adb, "responde", responder)
    erro, r = usar(p, "quadros", segundos=1)
    assert not erro and "133.3 ms" in r


def test_nao_continua_quando_muda_app(adb, monkeypatch):
    p = Portal()
    apps = iter([PACOTE, "org.teste.outro"])
    monkeypatch.setattr(p, "na_frente", lambda: next(apps))
    monkeypatch.setattr(p, "shell", lambda c: sf(JANELA) if c == "dumpsys SurfaceFlinger" else "16666666\n0 123 0")
    erro, r = usar(p, "quadros", segundos=1)
    assert erro and "mudou" in r
