"""PS5 na rede, pastas e links. Tudo de mentira: nao fala com a rede nem com o Portal."""

import pytest

from portal_mcp import guarda, ps5
from portal_mcp.portal import Portal
from testes.test_portal import adb, usar  # noqa: F401

LIGADO = b"HTTP/1.1 200 Ok\nhost-id:AABBCCDDEEFF\nhost-type:PS5\nhost-name:Sala da Maria\n"
REPOUSO = LIGADO.replace(b"200 Ok", b"620 Server Standby")


def test_ps5_diz_a_situacao_sem_nome_nem_identificador(monkeypatch):
    assert (ps5.ler(LIGADO), ps5.ler(REPOUSO)) == ("ligado", "em repouso")
    for lixo in (b"", b"oi", b"HTTP/1.1 200 Ok\nhost-type:PS4\n", LIGADO.replace(b"200", b"500"), b"\xff\xfe"):
        assert ps5.ler(lixo) is None
    monkeypatch.setattr(ps5, "procurar", lambda: ["em repouso"])
    assert usar(Portal(), "ps5_na_rede") == (False, "PS5: em repouso")
    monkeypatch.setattr(ps5, "procurar", list)
    assert "Nenhum PS5 respondeu" in usar(Portal(), "ps5_na_rede")[1]


def test_ps5_so_usa_a_rede_de_casa(monkeypatch):
    ips = ["192.168.0.5", "100.64.0.9", "8.8.8.8", "169.254.1.1"]
    monkeypatch.setattr(ps5.socket, "gethostbyname_ex", lambda _: ("pc", [], ips))
    assert ps5.meus_enderecos() == ["192.168.0.5"]


@pytest.mark.parametrize("de, para", [
    ("/sdcard/DCIM", "/sdcard/Fotos"), ("/sdcard/Android/data/a", "/sdcard/a"), ("/sdcard/a/b", "/sdcard/android/data/b"),
    ("/sdcard/a/b", "/sdcard/a/b/c"), ("/sdcard/a/b", "/sdcard/A/B"), ("/sdcard/a/b", "/data/b"), ("/sdcard/a/../b/c", "/sdcard/x"),
    ("/sdcard/a/b", "/sdcard/Extra/b"), ("/sdcard/a/b", "/sdcard"),
])  # fmt: skip
def test_mover_recusa(de, para):
    with pytest.raises(guarda.Bloqueado):
        guarda.mover(de, para)


def test_trava_de_pastas():
    for bom in (guarda.mover("/sdcard/a/b c", "/sdcard/d'e"), guarda.criar_pasta("/sdcard/PSP/$(id)")):
        guarda.conferir(("shell", bom))
    for ruim in ("mv -- /sdcard/a/b /sdcard/c", "mv -n -- /sdcard/a/b /sdcard/c; id", "mv -f -- /sdcard/a/b /sdcard/c",
                 "mkdir -p -- /sdcard/a", "mkdir -- /sdcard/a /sdcard/b", "mkdir -- /data/a", "mkdir -- /sdcard/$(id)",
                 "rm -- /sdcard/a/b"):  # fmt: skip
        with pytest.raises(guarda.Bloqueado):
            guarda.conferir(("shell", ruim))


def test_mover_confere_antes_e_depois(adb, monkeypatch):  # noqa: F811
    ha = {"/sdcard/a/b", "/sdcard/c", "/sdcard/c/tem"}
    monkeypatch.setattr(Portal, "existe", lambda _, c: c in ha)
    for destino in ("/sdcard/c/tem", "/sdcard/nao/b"):
        assert usar(Portal(), "mover_arquivo", caminho="/sdcard/a/b", destino=destino)[0]
    assert usar(Portal(), "mover_arquivo", caminho="/sdcard/a/x", destino="/sdcard/c/x")[0]
    assert not any(a[-1].startswith("mv ") for a in adb.feito)
    erro, texto = usar(Portal(), "mover_arquivo", caminho="/sdcard/a/b", destino="/sdcard/c/b")
    assert erro and "nao confirmou" in texto and ("shell", "mv -n -- /sdcard/a/b /sdcard/c/b") in adb.feito
    assert usar(Portal(), "criar_pasta", pasta="/sdcard/c")[0]
    assert usar(Portal(), "criar_pasta", pasta="/sdcard/nova") == (False, "Pasta criada: /sdcard/nova")


@pytest.mark.parametrize("link, fim", [
    ("https://youtu.be/dQw4w9WgXcQ?si=abc", "youtube.com/watch?v=dQw4w9WgXcQ"),
    ("https://www.youtube.com/watch?list=x&v=dQw4w9WgXcQ&t=9s", "youtube.com/watch?v=dQw4w9WgXcQ"),
    ("https://www.crunchyroll.com/pt-br/watch/GABCDEF12/nome-do-episodio", "crunchyroll.com/watch/GABCDEF12"),
    ("https://www.netflix.com/br/title/80057281?x=1", "netflix.com/title/80057281"),
])  # fmt: skip
def test_link_vira_so_o_video(link, fim):
    comando, _ = guarda.link(link)
    guarda.conferir(("shell", comando))
    assert fim in comando and "si=" not in comando and "list=" not in comando


@pytest.mark.parametrize("link", [
    "http://youtu.be/dQw4w9WgXcQ", "https://youtube.com.mal.org/watch?v=dQw4w9WgXcQ", "https://mal.org/?https://youtu.be/dQw4w9WgXcQ",
    "https://youtu.be/dQw4w9WgXcQQ", "https://www.netflix.com/clearcookies", "intent://x", "https://www.youtube.com/watch?v=a'b;reboot12",
    "https://youtu.be@mal.org/dQw4w9WgXcQ",
])  # fmt: skip
def test_link_de_fora_e_recusado(link):
    with pytest.raises(guarda.Bloqueado):
        guarda.link(link)


def test_trava_recusa_link_mexido():
    bom = guarda.link("https://youtu.be/dQw4w9WgXcQ")[0]
    for ruim in (bom + "; id", bom.replace("-p com.google.android.youtube", "-p com.android.chrome"), bom + " --ez x true",
                 "am start -a android.intent.action.VIEW -d https://mal.org -p com.google.android.youtube"):  # fmt: skip
        with pytest.raises(guarda.Bloqueado):
            guarda.conferir(("shell", ruim))
