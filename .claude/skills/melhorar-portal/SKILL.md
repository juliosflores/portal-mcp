---
name: melhorar-portal
description: Criar ou melhorar uma ferramenta do Portal MCP, testar sem um Portal e preparar o PR. Use quando um contribuidor pedir "cria uma ferramenta que...", "adiciona esse comando", "melhora o MCP", "corrige esse bug do portal-mcp", "prepara o PR", "quero contribuir" / "add a tool", "fix this bug", "open a PR".
---

Ler `AGENTS.md` inteiro e `CONTRIBUTING.md` antes. Responder na lingua de quem pede.

1. **Precisa mesmo?** Cada ferramenta gasta contexto de quem usa. Primeiro tentar um parametro numa que ja existe. Se precisar mudar o
   app Android, anotar em `docs/PENDENCIAS.md` e parar: PR so de Python nao muda Java, APK, versao nem `APK_SHA256`.
2. **Base:** `python -m pytest -q` e `ruff check .` antes de mexer.
3. **Trava primeiro** (`portal_mcp/guarda.py`), so se precisar de comando novo: texto exato em `_LEITURA`/`_ACAO`, ou funcao que monta o
   comando e, em `_shell`, refaz e compara. Teste do que passa **e** do que e recusado (`; id`, outro caminho, outra opcao).
4. **Nunca:** comando livre; gravar sistema, root, fastboot, particao, apagar dados; enfraquecer recusa ou teste; tocar nas telas do painel
   que so o dono usa; responder a janela de confirmacao; chamar `_run` fora de `Portal._adb`.
5. **Funcao:** leitura do texto do Android em `leitura.py`, uso do Portal em `portal.py`, ferramenta em `servidor.py` com `@ferramenta(LE|MEXE|FIXA|SERIO)`
   e descricao curta.
6. **Privacidade:** resposta nao traz serie, IP, nome de rede, e-mail nem mensagem de erro de app. Campo novo no relatorio
   (`relatorio.py`) so com formato fechado e caso em `testes/test_relatorio.py`.
7. **Testes** com o `AdbFalso` de `testes/test_portal.py`. Ferramenta nova entra no conjunto de `test_nao_existe_ferramenta_de_comando_livre` e,
   se so le, em `SO_LEEM` (`test_mcp_melhorias.py`).
8. **Documentar:** os dois README (tabela e numero, `test_documentacao.py` cobra), `usar-portal`, CHANGELOG ("nao publicado"), `docs/PEDIDOS.md`.
9. **Portal de verdade** so se a pessoa tiver um e pedir: avisar que vai usar a tela e comecar por leitura. No PR, dizer o que foi e o que
   nao foi testado no aparelho. Sem aparelho, dizer isso.
10. **PR:** ramo proprio, commits pequenos com e-mail noreply, sem dado pessoal. Push e abrir o PR so com o sim da pessoa.
