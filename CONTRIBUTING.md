# Contributing

[Português](#em-português)

Ideas and bugs: [open an issue](https://github.com/juliosflores/portal-mcp/issues/new/choose), any language. To help test, ask Claude for "a Portal MCP test report" and paste it in.

## Set up
Windows 10 or 11, Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

```powershell
git clone https://github.com/<you>/portal-mcp
cd portal-mcp
uv sync --locked
```

## Test without a Portal
```powershell
uv run pytest -q
uvx ruff@0.17.8 check .
```
No test touches a device: `testes/test_portal.py` has `AdbFalso`, a fake adb that records every command. Use its `adb` fixture and `usar(Portal(), "tool_name", ...)`.
`testes/chamar.py` is different: it drives a **real** Portal. Only run it on your own, on purpose.

## How to add a tool
Every tool costs context for everyone who uses the server. Try a parameter on an existing tool first. Names and replies are in Portuguese, like the rest.

1. **Lock** (`portal_mcp/guarda.py`). It is a list of what is allowed, so a new command is refused. Add the exact text, or a function that builds the command and a check in `_shell` that rebuilds it and compares. Test what passes and what is refused.
2. **Function.** Parse Android's text in `leitura.py`, talk to the Portal through `Portal.shell` or `Portal._adb` in `portal.py`, and register it in `servidor.py` with `@ferramenta(LE)` (read only), `MEXE`, `FIXA` or `SERIO`, with a short docstring.
3. **Test** with the fake adb, including the failure case. Add the name to the set in `test_nao_existe_ferramenta_de_comando_livre`, and to `SO_LEEM` if it only reads.
4. **Document** in both READMEs (a test checks the names and the count), `.claude/skills/usar-portal/SKILL.md`, `CHANGELOG.md` and `docs/PEDIDOS.md`.

What the server already covers, screen by screen: [docs/COBERTURA.md](docs/COBERTURA.md) (in Portuguese).

Claude Code users: the `melhorar-portal` skill in this repository walks through the same steps.

## Limits we do not change
No free-form commands. No root, flashing, fastboot, partitions or data wiping: there is no public recovery. Install, uninstall, restart and Wi-Fi debugging keep asking the owner in a window. Calibration stays out of the PC's reach. A PR that weakens a refusal or an existing test will not be merged. Read [AGENTS.md](AGENTS.md) (in Portuguese) for the reasons.

No serial numbers, IP addresses, Wi-Fi names, e-mails, keys or screenshots in code, tests, commits or issues. Commit with your GitHub noreply e-mail.

## Send the PR
Fork, make a branch, keep commits small, fill in the template and say what you tried on a real Portal. Changes to the Android app (`painel/`) are welcome as separate PRs; never commit an APK or signing key.

## Em português

Ideias e erros: [abra uma issue](https://github.com/juliosflores/portal-mcp/issues/new/choose). Para ajudar a testar, peça ao Claude "um relatório de teste do Portal MCP" e cole lá.

**Ambiente:** Windows 10 ou 11, Python 3.12 ou mais novo e uv. `uv sync --locked`, depois `uv run pytest -q` e `uvx ruff@0.17.8 check .`.
Nenhum teste toca num aparelho: o `AdbFalso` de `testes/test_portal.py` é um adb de mentira. Já o `testes/chamar.py` usa um Portal de verdade.

**Ferramenta nova** (antes, tente um parâmetro numa que já existe):
1. **Trava** (`guarda.py`): texto exato ou padrão fechado, com teste do que passa e do que é recusado.
2. **Função:** leitura em `leitura.py`, uso do Portal em `portal.py`, ferramenta em `servidor.py` com `@ferramenta(...)` e descrição curta.
3. **Teste** com o adb de mentira, e o nome nos conjuntos de `test_portal.py` e `test_mcp_melhorias.py`.
4. **Documentação:** os dois README, a skill `usar-portal`, o CHANGELOG e `docs/PEDIDOS.md`.

**PR:** fork, ramo próprio, commits pequenos com o e-mail noreply, preencher o modelo e dizer o que foi testado num Portal.
Sem comando livre, sem enfraquecer trava, sem dado pessoal. Os motivos estão no [AGENTS.md](AGENTS.md).
