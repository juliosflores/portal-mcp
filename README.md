# portal-mcp

Deixa o Claude mexer no PlayStation Portal com Android (Q-HEN): ver a tela, tocar, abrir apps, mandar arquivos e medir o video.

## Instalar
Precisa do `adb`, do `uv` e do Python 3.12 ou mais novo.
```
uv sync --frozen --no-build
```
Crie `serie.txt` com o numero de serie do seu Portal (1a coluna de `adb devices`) e registre:
```
claude mcp add -s user portal -- <pasta>/.venv/Scripts/python.exe <pasta>/iniciar.py
```

## Como usar
1. Cabo no PC e, no Portal, tocar em "USB Hub" ate aparecer "USB-C" (os controles param enquanto isso).
2. Abrir uma sessao nova do Claude e pedir: "como esta o Portal?", "abre o YouTube no Portal", "qual a resolucao desse video?".
3. No fim: "volta os controles do Portal".

Sem cabo: com a "Depuracao por Wi-Fi" ligada no Portal, na mesma rede, o Claude conecta sozinho e os controles seguem funcionando.

## O que faz
| Assunto | Ferramentas |
|---|---|
| Tela | `snapshot`, `screenshot`, `tap`, `swipe`, `type`, `key` |
| Situacao | `estado` (bateria, temperatura, espaco, Wi-Fi, app), `video` (resolucao real) |
| Apps | `apps`, `abrir_app`, `fechar_app`, `instalar_apk`*, `desinstalar_app`* |
| Arquivos | `ver_pasta`, `enviar_arquivo`, `buscar_arquivo` (so em /sdcard, nunca por cima de outro) |
| Q-HEN | `usb_hub`, `desempenho` |
| Conexao | `reconectar`, `ligar_depuracao_wifi`*, `reiniciar`* |

\* So com o sim do dono.

## Seguranca
Projeto pessoal, sem garantia e sem ligacao com a Sony ou com o autor do Q-HEN.
So roda comandos de uma lista fechada (`portal_mcp/guarda.py`). Gravar sistema, root e fastboot nao existem aqui. Nao manda dados para fora.

## Pastas
`android_pilot/` base adaptada · `portal_mcp/` parte do Portal · `apk-teste/` app de treino · `testes/`

Derivado de [android-mcp-server](https://github.com/minhalvp/android-mcp-server), Apache-2.0. Mudancas em `NOTICE`.
