"""Cada idioma do app tem que ter todos os textos, sem sobra, com os mesmos espacos nas pontas e as mesmas quebras."""

import re
from pathlib import Path

import pytest

PAINEL = Path(__file__).parents[1] / "painel"
TEXTO = r'"((?:[^"\\]|\\.)*)"'
INGLES = {
    en
    for java in (PAINEL / "src").glob("*.java")
    for _, en in re.findall(r"\bt\(" + TEXTO + "," + TEXTO + r"\)", java.read_text("utf-8"))
    if en.strip()
}


def pontas(s):
    return s[: len(s) - len(s.lstrip())], s[len(s.rstrip()) :]


@pytest.mark.parametrize("idioma", ["es", "fr", "de", "ja", "ko", "zh", "vi", "ru"])
def test_idioma_completo(idioma):
    linhas = (PAINEL / "idiomas" / f"{idioma}.txt").read_text("utf-8").splitlines()
    pares = dict(linha.split("=>", 1) for linha in linhas if linha)
    assert len(pares) == len([linha for linha in linhas if linha])
    assert pares.keys() == INGLES
    for en, outro in pares.items():
        assert outro.strip() and "\ufffd" not in outro, en
        assert en.count("\\n") == outro.count("\\n"), en
        assert en.count("%") == outro.count("%"), en
        assert pontas(en) == pontas(outro), en
