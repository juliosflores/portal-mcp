# portal-mcp

MCP para o Claude operar o PlayStation Portal do dono (Android 15, Q-HEN) pelo adb. `android_pilot/` e a copia da
base (Apache-2.0); `portal_mcp/` e o nosso. O MCP roda no PC; o painel Android é opcional.

**Comece por `docs/PEDIDOS.md`**: todo pedido do dono e dos foruns, com a situacao. Pedido novo entra la na hora; senao se perde.

## Regras (com o porque)
- **O Portal nao tem recuperacao publica.** Nunca por aqui: gravar sistema, root, fastboot, particao, slot, apagar dados.
- **`portal_mcp/guarda.py` e lista do que PODE.** Comando novo nasce bloqueado: acrescentar o texto exato ou padrao
  fechado, com teste do que passa e do que tem que ser recusado. Nunca criar ferramenta de comando livre.
- **Tudo ao Portal passa por `Portal._adb`.** Nao chamar `_run` direto de outro lugar: pularia a trava.
- **Instalar, desinstalar, reiniciar e ligar depuracao sem fio: so com o sim do dono no chat.** O dono também confirma
  na janela do Windows. Nunca automatizar a resposta.
- **So o aparelho do `serie.txt`** (fora do git). O PC tambem ve celulares; a base pegava o primeiro da lista.
- **Botao do Q-HEN: painel aberto, um toque, conferir.** Com o painel fechado o Android guarda o toque e o entrega
  quando alguem abre o painel; dois toques se anulam. `setprop` direto e negado ao adb.
- **Texto de risco** (`texto_de_risco`): comparar por palavra, nunca com tudo grudado. Palavra nova entra em `TELAS_DE_RISCO`
  nos testes. So app que apenas mostra video entra em `_SO_VIDEO`; navegador nao, porque abre pagina de roteador.
- **Atalho dos jogos** (`_jogo_direto`): so botao e analogico, app baixado e declarado em `app_esperado`. Toque, tecla e texto
  sempre leem a tela. App que mexe no sistema (Q-HEN, Magisk) entra em `_MEXE_NO_SISTEMA`.
- **Sequencia de botoes**: so pelo atalho dos jogos. A tela e conferida uma vez, entao fora de um jogo o 2o botao cairia noutra tela.
- **`testar_rede` so aceita IP da casa ou do Tailscale.** Nunca vira teste para a internet.
- **`erros_recentes` nao mostra a mensagem do erro**: pode trazer dado pessoal do app.
- **Codigo do Chiaki nunca entra aqui**: e AGPL e precisa de internet. Fica em github.com/juliosflores/chiaki-portal; este app so o abre.
- **O APK nao pede INTERNET de proposito.** Nada sai do Portal por ele; recurso que precise de rede fica no MCP.
- **Calibracao so provisoria.** Nunca enviar ao controle `0x80 [3,1]`, `[3,2,...]` (gravar/destravar) nem `[1,1]` (reiniciar).
  A tela `.Calibrar` fica fora do alcance do PC.
- **`relatorio.py` vai para issue publica:** so numero ou valor de formato fechado; nunca texto cru do Android nem mensagem de erro.
- **Ferramenta nova:** receita em `CONTRIBUTING.md` e skill `melhorar-portal`; atualizar `docs/COBERTURA.md`.
- **Texto novo no app vai com `Fala.t("portugues","ingles")`** e uma linha em cada `painel/idiomas/XX.txt`; `testes/test_idiomas.py`
  cobra. Nunca traduzir o que e chave, preferencia ou resposta do `Canal`.
- **README.md e INSTALL.md sao em ingles** (o publico e de fora); README.pt-BR.md e INSTALAR.md acompanham.
- **`janela_instalar.py` e so tela**: o trabalho fica em `instalar.py`, com a mesma trava.
- **`Instalar.cmd` usa o MCP para por o APK**, nunca `adb install`: senao pularia a janela do dono.
- **Nao repetir acao que falhou no meio**: pode ter acontecido. Olhar a tela antes.
- Nao usar `adb kill-server` nem `root`: derruba as outras sessoes e a conexao sem fio.
- Avisar o dono antes de tomar a tela: ele pode estar vendo video.
- Nao mexer em `..\ps-portal`. `apk-teste/montar.sh` so le as ferramentas de la.
- **Repositorio publico:** nada de numero de serie, e-mail, nome de Wi-Fi, foto de tela ou chave. Commit com e-mail noreply.

## Testar
```
.venv/Scripts/python -m pytest -q          # adb de mentira, nao toca em aparelho
ruff check .
.venv/Scripts/python testes/chamar.py <pasta-fotos> estado video screenshot     # Portal DE VERDADE
powershell -ExecutionPolicy Bypass -File painel/montar.ps1 -Ferramentas <pasta>   # app do Portal; arte em painel/arte/preparar.ps1
bash apk-teste/montar.sh                   # app de treino: tamanhos de video conhecidos, botoes, campo de texto
```
O monitor só usa estado, diagnostico, video e quadros. Verifique a interface sem aparelho com `.venv/Scripts/python monitor.py --demo`.

Depois de mudar o codigo, abrir uma sessao nova do Claude: a antiga continua com o MCP velho.

## Ambiente
`Instalar.cmd` (roteiro em `INSTALAR.md`). Registrado com `claude mcp add -s user portal`. Fora do git: `.venv/`, `recebidos/`, `serie.txt`, `tailscale.txt`,
`apk-teste/saida/` (APK e a chave de teste). Atualizar biblioteca = conferir de novo em osv.dev (a base vinha com Pillow e PyJWT furados).

## Limites conhecidos
- `type` com Unicode usa o painel e substitui a área de transferência. Não usar para segredos.
- `video` nao enxerga app que desenha o video na propria janela (TextureView).
- Foto de video protegido (Netflix etc.) pode sair preta.
