<img src="docs/imagens/banner.jpg" width="100%" alt="Desenho de um PlayStation Portal com a tela inicial do Portal MCP: pronto para jogar, bateria em 82%, modos Jogar, Filme e Economizar, Wi-Fi, Tailscale, hora de dormir e Bluetooth.">

# Portal MCP

Um app que testa e ajusta um PlayStation Portal que **já roda Android (Q-HEN)**. Se você quiser, um servidor no PC deixa o Claude operar o Portal por você.

[![Downloads](https://img.shields.io/github/downloads/juliosflores/portal-mcp/total?label=downloads&color=0070d1)](https://github.com/juliosflores/portal-mcp/releases)

**[⬇ Baixar](https://github.com/juliosflores/portal-mcp/releases/latest)** · [English](README.md) · [Mudanças](CHANGELOG.md) · [Ideias e problemas](https://github.com/juliosflores/portal-mcp/issues/new/choose)

> **Quer ajudar a testar?** Saiu a [1.1.0 beta 1](https://github.com/juliosflores/portal-mcp/releases/tag/v1.1.0-beta1). O botão de baixar acima continua na 1.0.0, a versão estável. Esta página fala das duas: o que é novo na beta está marcado com **(1.1 beta)**.

Ele não instala Android, não desbloqueia nada e não mexe nas partições do sistema. Projeto pessoal, sem garantia. Sem ligação com a Sony nem com o autor do Q-HEN.

<sub>As imagens desta página são desenhos feitos com a arte e os textos do app em inglês, com números de exemplo. Não são fotos nem capturas de tela.</sub>

## Instalar em 3 passos

1. **Baixe** o ZIP da [última versão](https://github.com/juliosflores/portal-mcp/releases/latest) e extraia numa pasta que não vai mudar de lugar.
2. **Dê dois cliques em `Instalar.cmd`.** Abre uma janela com botões. Se faltar o ADB, a ferramenta do Google, ela pergunta antes de baixar.
3. **Ligue o Portal no cabo** e siga a janela. Ela acha o Portal, pede o seu sim e instala o app.

No fim, toque em "USB Hub" até aparecer "DualSense". Os controles do Portal param enquanto estiver em "USB-C".

**O que precisa antes**

- Um PlayStation Portal que já roda Android com Q-HEN.
- Depuração USB ligada no Portal e um cabo USB-C que passe dados.
- Windows 10 ou 11.
- Claude Code, só se você quiser a parte de IA. Marque essa opção no instalador.

**Outros jeitos**

- **Só o app, sem PC:** copie o APK da mesma página para o Portal e abra lá. Android 13 ou mais novo. Os hashes SHA-256 estão junto.
- **Deixar o Claude instalar:** abra o Claude Code no Windows e cole isto.

> Leia https://github.com/juliosflores/portal-mcp/blob/main/INSTALAR.md e instale o Portal MCP para mim.

Se o Windows bloquear o `Instalar.cmd`, não desligue a proteção: use o APK. O guia completo está em [INSTALAR.md](INSTALAR.md).

## O que o app faz

Funciona sem PC e sem IA. Ele não tem permissão de internet, então o app não manda nada para fora.

### Jogar

<img src="docs/imagens/play.jpg" width="100%" alt="Desenho da aba Jogar: lista com controles, bateria, temperatura, Wi-Fi, espaço e tempo de tela, ao lado de brilho, volume e atalhos dos testes.">

- Uma checagem só antes do jogo: controles, bateria e quanto ela ainda dura, calor, Wi-Fi, espaço e tempo de tela. Quase todo item abre o lugar onde se resolve.
- **Botão Jogar (1.1 beta):** grande, na aba Início. Abre o app de Remote Play que você tem instalado.
- **Em casa (1.1 beta):** pausa o Tailscale e abre o Remote Play direto pelo Wi-Fi.
- Os modos Jogar e Economizar ajustam brilho e tempo de tela com um toque. Na 1.1 beta, o modo Jogar se chama Modo jogo.
- Atalhos para os seus apps na aba Início.
- **Jogar fora de casa:** seis passos que mostram onde parou. O app confere a internet, o app de Remote Play e o Tailscale. O que fica no PS5 e em casa você marca. Na 1.1 beta ele também pergunta o que fica ligado em casa (TV com Android, celular velho, Apple TV, PC ou só o PS5 desbloqueado) e mostra os passos.

### Filme

<img src="docs/imagens/movie.jpg" width="100%" alt="Desenho da janela do modo Filme: brilho em 50%, economia do Android, Bluetooth, Tailscale e os botões Cancelar e Ligar.">

- Põe o brilho que você escolher, começando em 50%, e deixa a tela acesa por até 60 minutos sem toque.
- Ao desligar, o brilho e o tempo de tela de antes voltam. Ele foi feito para devolver os ajustes também depois de reiniciar.
- Oferece a economia do Android, desligar o Bluetooth e pausar o Tailscale. Você decide cada um.
- Quanto de bateria ele economiza **ainda não foi medido**.

### Controle

<img src="docs/imagens/controls.jpg" width="100%" alt="Desenho do teste do controle: botão xis aceso, R2 em 64%, analógico esquerdo inclinado e o círculo desenhado por cada analógico.">

- **Botões e analógicos:** aperte algo e ele acende no desenho do Portal. Conta 16 botões e mostra por quanto tempo você segurou.
- **Outros botões:** mostra o nome e o número que o Android dá, inclusive ao PS.
- **Giro do analógico:** gire cada um para ver o erro médio, o lado mais curto e quanto ele sobra do centro quando solto.
- **Desgaste com o tempo:** guarda um resultado por dia. Depois de uma semana, mostra como os analógicos estavam.
- **Vibração:** fraca e forte.
- **Gatilhos adaptativos:** duro, de arma e pulsando. O efeito é desligado no fim.
- **Movimento:** um nível que acompanha a inclinação do Portal.
- **Calibração provisória:** ajusta o centro e o alcance de analógico trocado ou torto. Nunca grava na memória permanente do controle. Reiniciar deve desfazer, mas isso ainda não foi confirmado.
- **Teclado:** um campo de texto para testar a escrita.

### Tela e Som

- Brilho, volume e tempo até a tela apagar. No Portal testado, o Android ignorou a mudança de volume: use os botões físicos.
- Teste do toque: passe o dedo pela grade inteira. O quadrado que ficar escuro não sentiu o toque.
- Teste de som: junte o clique com o clarão e leia o atraso do fone em milissegundos. Também toca só o lado esquerdo ou só o direito.

### Bateria e cabo

- Watts entrando ou saindo agora, a média e um gráfico ao vivo.
- Conta quantas vezes o carregador caiu enquanto você mexe no cabo.
- Gráfico da bateria de 24 horas e quanto ela perde por hora com a tela apagada.
- Aviso opcional em 80%. Ele só avisa. Cortar a carga exigiria root.

### Wi-Fi

- Sinal, faixa e canal.
- Avisa quando o sinal está fraco ou em 2,4 GHz. Se o canal é dividido com radar, sugere outros para quando o jogo engasgar.

### Bluetooth

- Mostra se há fone conectado e o nome dele. Um toque abre os ajustes de Bluetooth.

### E mais

- **Hora de dormir:** pausa o vídeo ou a música depois de 30, 60 ou 90 minutos.
- **Segurar apps que abrem sozinhos ao acordar:** opcional e desligado de fábrica. Serve para barrar app de jogo que abre toda vez que o Portal acorda.
- **10 idiomas:** um botão no topo troca entre português, inglês, espanhol, francês, alemão, japonês, coreano, chinês, vietnamita e russo, ou segue o Portal.
- **Relatório:** copia modelo, versão do Android, bateria, sinal do Wi-Fi e dados do controle para colar quando pedir ajuda. Sem número de série, conta, nome da rede ou endereço.
- **Tailscale:** liga e desliga a VPN que você já tem.
- **Acesso do PC:** veja os últimos pedidos, pause tudo ou libere por uma hora.

## O que o MCP faz

Ele roda no seu PC e dá ao Claude Code **50 ferramentas** para o Portal, por cabo, Wi-Fi ou Tailscale. É só falar:

| Você diz | O que acontece |
|---|---|
| "Meu Portal está pronto para jogar?" | Confere controles, bateria, calor, Wi-Fi, espaço e rede. Diz se o problema parece ser a rede ou o aparelho |
| "A imagem trava de vez em quando" | Mede a rede por 30 segundos, conta os engasgos e sugere outra faixa ou canal |
| "Por que aquele app fechou?" | Lista os últimos fechamentos e o motivo: memória, travamento, erro ou fechado por você |
| "Dá para jogar fora de casa?" | Confere o app de Remote Play e o Tailscale, e lista o que só você confere no PS5 e em casa |
| "O carregador ou o cabo está ruim?" | Acompanha a carga por até 60 segundos e conta quantas vezes caiu enquanto você mexe no cabo |
| "O que está enchendo o espaço?" | Lista quanto cada subpasta ocupa, da maior para a menor |
| "Faz um relatório de teste" | Escreve um relatório sem dado pessoal, pronto para colar numa issue do GitHub |
| "Meu PS5 está ligado?" | Pergunta na rede de casa e diz ligado, em repouso ou sem resposta. Não acorda o PS5 |
| "Abre este link do YouTube no Portal" | Abre aquele vídeo. Vale também para títulos do Crunchyroll e da Netflix |
| "Abre o YouTube" | Abre o app e confere se ele está na tela |
| "Pausa o vídeo" | Manda pausar ou pular sem ler a tela |
| "Qual a resolução desse vídeo?" | Mede a camada de vídeo na tela |
| "Manda esta pasta para o Portal" | Confere o espaço, copia e nunca passa por cima de um arquivo |
| "Faz uma cópia dos meus saves do PPSSPP" | Copia a pasta de saves para o PC com dia e hora |
| "Grava a tela por 10 segundos" | Salva um MP4 no PC, sem som |
| "Põe o brilho em 40%" | Muda e confere o resultado |
| "Liga o modo Filme" **(1.1 beta)** | Baixa o brilho e devolve os seus ajustes quando você desliga |
| "Pausa daqui a meia hora" **(1.1 beta)** | Marca a hora de dormir no app |
| "Quanto gastou de bateria hoje?" **(1.1 beta)** | Lê as últimas 24 horas no app |
| "Volta os controles do Portal" | Põe o USB Hub em DualSense |

<details>
<summary><b>As 50 ferramentas</b></summary>

| Assunto | Ferramentas |
|---|---|
| Situação | `estado`, `diagnostico`, `pronto_para_jogar`, `bluetooth` |
| Problemas | `testar_rede`, `testar_cabo`, `ps5_na_rede`, `erros_recentes`, `por_que_fechou` |
| Vídeo | `video`, `quadros`, `midia` |
| Tela | `snapshot`, `screenshot`, `gravar_tela`, `tap`, `swipe`, `arrastar`, `type`, `key` |
| Jogos | `controle`, `analogico`, `sequencia`, `treino` |
| Ajustes | `brilho`, `volume`, `tempo_de_tela`, `tailscale`, `modo_filme`, `hora_de_dormir`, `historico_bateria`, `ajuste_app`, `tela_de_teste` |
| Apps | `apps`, `jogar`, `abrir_app`, `abrir_link`, `fechar_app`, `instalar_apk`*, `desinstalar_app`* |
| Arquivos | `ver_pasta`, `criar_pasta`, `mover_arquivo`, `enviar_arquivo`, `buscar_arquivo` |
| Q-HEN | `usb_hub`, `desempenho` |
| Conexão | `reconectar`, `ligar_depuracao_wifi`*, `reiniciar`* |

\* Abre uma janela no PC e espera você responder.

**Só na 1.1 beta:** `testar_cabo`, `modo_filme`, `hora_de_dormir`, `historico_bateria`, `ajuste_app`, `tela_de_teste` e `jogar`. Menos o `testar_cabo`, todas precisam também do app 1.1 no Portal. `jogar` só funciona com o [Chiaki Portal](https://github.com/juliosflores/chiaki-portal), a versão deste app com o Remote Play do PS5 dentro.

</details>

**Sem o Claude:** o `Monitor.cmd` abre uma janela no Windows com situação, temperatura, teste de rede e erros recentes.

## Relacionado: Chiaki Portal

O [Chiaki Portal](https://github.com/juliosflores/chiaki-portal) é este app com o Remote Play do PS5 dentro. É um projeto separado porque o código dele tem outra licença (AGPL) e precisa de internet. Os dois usam o mesmo nome de app no Android, então fica só um: se você tem o Chiaki Portal, não instale este APK.

## Extra: trocar ✕ e ○

Um [guia curto](docs/botoes.md) dos apps que deixam trocar.

## Extra: driver Turnip para emuladores

Um driver de vídeo feito para a GPU do Portal. Pode ajudar emuladores que aceitam driver próprio, como o PPSSPP.

**[Baixar e ver o passo a passo](extras/turnip/README.md#em-português)**

Foi feito e publicado por **TheFloW**, autor do Q-HEN, em [TheOfficialFloW/mesa](https://github.com/TheOfficialFloW/mesa). Aqui está uma cópia sem alteração. **Não testamos em jogo**, e o resultado varia. Ele não muda streaming, outros apps nem o sistema.

## Segurança

Não existe jeito público de recuperar um Portal travado. Por isso o servidor tem limites fixos:

| Ele nunca | Por quê |
|---|---|
| Faz root, grava sistema, usa fastboot ou escreve em partição | Um erro ali pode matar o Portal |
| Roda comando livre | Só passa o que está numa [lista fechada](portal_mcp/guarda.py). O resto é recusado |
| Toca dentro das Configurações do Android | Um toque errado ali pode mudar ou apagar algo importante |
| Desativa pacote do sistema | Pelo menos dois donos ficaram [presos no logo](INSTALL.md#a-package-you-should-never-disable) assim |
| Instala, desinstala, reinicia ou liga a depuração por Wi-Fi sozinho | Abre uma janela no seu PC. Sem resposta em 60 segundos, é não |
| Grava a calibração na memória do controle | Um valor ruim ficaria para sempre |

Nos outros apps, ele também recusa tocar em telas que parecem restauração ou atualização.

Você pode pausar o acesso do PC pelo app a qualquer hora. Uma ação que já começou ainda termina.

O seu cliente de IA pode mandar fotos e textos da tela para o modelo. Não deixe nada pessoal aparecendo.

Essas travas diminuem o risco. Não acabam com ele.

## O que foi testado e o que não foi

Tudo foi usado em **um** Portal, com Q-HEN e Android 15.

**Conferido no Portal**

- A tela inicial do app e o teste do controle. 12 dos 16 botões responderam. Falta conferir Create, Options, L3 e R3.
- A calibração. O erro médio do giro foi de 15% para 6% no esquerdo e de 9% para 5% no direito.
- Os três efeitos de gatilho, o teste de teclado, o teste do toque e ligar o modo Filme.
- O botão de idioma (do português para o inglês e de volta) e a tela Bateria sem o carregador.
- Abrir um link do YouTube, pausar e continuar, arrastar na tela e achar um PS5 ligado.
- O servidor por cabo e Wi-Fi: situação, checagem antes de jogar, por que um app fechou, toques, texto, mandar arquivo e pasta inteira, cópia com data, instalar apps, USB Hub, Tailscale, brilho e tempo de tela.

**Ainda não conferido**

- **1.1.0 beta 1:** o app publicado foi montado e passou nos testes automáticos, mas esse arquivo exato não foi instalado num Portal. O Início novo, com o botão Jogar grande, foi visto no Chiaki Portal, que usa as mesmas telas. Falta conferir o botão Em casa, os passos novos de Jogar fora de casa e as ferramentas novas que comandam o app.
- Se reiniciar desfaz a calibração, ou devolve os ajustes quando o modo Filme estava ligado.
- A economia de bateria do modo Filme.
- As telas redesenhadas da 1.0.0 no conjunto. Pode haver texto cortado.
- Os outros idiomas na tela, a Bateria carregando, aviso de 80%, histórico dos analógicos e a opção que barra apps ao acordar.
- Tudo com fone Bluetooth, inclusive o teste de som.
- Botões enviados pelo Claude num jogo de verdade, e reiniciar pelo Claude.
- Pular (`midia`), links do Crunchyroll e da Netflix (`abrir_link`) e um PS5 em repouso (`ps5_na_rede`).
- Os passos de "Jogar fora de casa", na tela e longe de casa.
- O driver Turnip num jogo.
- O instalador com um Portal nunca cadastrado, e num PC que nunca teve Python.

As listas completas estão em [docs/PENDENCIAS.md](docs/PENDENCIAS.md) e [docs/PEDIDOS.md](docs/PEDIDOS.md).

## Ideias e problemas

Testou em outro Portal? [Conte o que aconteceu](https://github.com/juliosflores/portal-mcp/issues/new/choose), bom ou ruim. Há um formulário para ideias e outro para problemas. Pode escrever em qualquer idioma.

Para um problema, abra Atividade no app, toque em **Copiar relatório** e cole lá. Não publique número de série, IP nem imagem em que apareça uma conta.

Para corrigir uma tradução, veja [painel/TRADUZIR.txt](painel/TRADUZIR.txt).

## Detalhes técnicos

<details>
<summary><b>Instalar à mão no Windows</b></summary>

1. Instale Python 3.12 ou mais novo com Tcl/Tk, Android Platform Tools (`adb`) e `uv`. Extraia o ZIP numa pasta permanente e abra o PowerShell nela.
2. Prepare as dependências e teste o servidor, sem tocar no aparelho:

```powershell
uv sync --frozen --no-build
.venv/Scripts/python.exe configurar.py --local
```

3. Ligue um único Portal no cabo, ponha o USB Hub em USB-C e autorize a depuração. Este comando confere o modelo e cria o arquivo privado `serie.txt`, que não deve ser publicado:

```powershell
.venv/Scripts/python.exe configurar.py --vincular
```

4. Registre no Claude Code uma vez e abra uma sessão nova:

```powershell
claude mcp add -s user portal -- "$PWD/.venv/Scripts/python.exe" "$PWD/iniciar.py"
```

Para conferir um Portal já cadastrado, rode `.venv/Scripts/python.exe configurar.py`.

Para atualizar, guarde `serie.txt`, `tailscale.txt` e `painel/saida`, troque os arquivos da pasta, rode `uv sync --frozen --no-build` e abra uma sessão nova.

</details>

<details>
<summary><b>Monitor de Windows</b></summary>

Dê dois cliques em `Monitor.cmd` depois de cadastrar o Portal. F5 atualiza. O gráfico guarda até 60 leituras de temperatura da CPU e some ao fechar a janela.

O monitor só lê: não manda toques, não instala nada e não guarda capturas. O nome do app na tela pode aparecer. Para ver com dados de exemplo, use `.venv/Scripts/python.exe monitor.py --demo`.

</details>

<details>
<summary><b>Usar fora de casa</b></summary>

Tenha o Tailscale com a conta aberta no Portal e no PC. Em casa, peça uma vez para ligar o Tailscale: o MCP anota o endereço em `tailscale.txt`, fora do Git. Fora de casa, `reconectar(via="tailscale")` usa esse endereço.

A depuração por Wi-Fi do Android desliga ao trocar de rede e volta com outra porta. Nesse caso, leia a porta na tela do Portal e use `reconectar(via="tailscale", porta=...)`. Este caminho ainda não foi testado com o PC fora da rede de casa.

</details>

<details>
<summary><b>Botões, toques e texto</b></summary>

- `app_esperado` leva o nome exato do pacote, que `apps` mostra. Se outro app estiver na frente, o comando é recusado. Em jogo, informe sempre: a resposta fica bem mais rápida.
- `controle(botoes=["L1", "X"], duracao_ms=350)` segura de 1 a 4 botões por 20 a 2000 ms. Alguns jogos só aceitam controle físico.
- `analogico(x=-40, y=70, duracao_ms=300)` move só o analógico esquerdo, de -100 a 100, e volta ao centro. Cima é Y negativo.
- `sequencia` manda de 2 a 6 passos de botão num envio só, em app baixado.
- `tap(texto="Continuar")` exige um único resultado visível e habilitado. `snapshot(buscar="continuar", aguardar_segundos=10)` espera o texto aparecer.
- Texto com acento precisa do app instalado e substitui a área de transferência do Portal. Não use para senhas.
- Se uma ação falhar no meio, olhe a tela antes de repetir.

</details>

<details>
<summary><b>Medir vídeo e quadros</b></summary>

- `estado()` esconde IP e nome do Wi-Fi. Eles só aparecem com `estado(incluir_rede=True)`.
- `video(segundos=25)` mede o recorte da camada de vídeo e a área que ela ocupa. Não confirma a resolução original do stream. App que desenha o vídeo na própria janela pode não aparecer.
- `quadros(segundos=3)` estima os FPS e os intervalos entre quadros apresentados. Não mede a taxa do servidor nem o atraso do controle. Sem dados suficientes, ele não chuta.
- Foto ou gravação de vídeo protegido pode sair preta.

</details>

<details>
<summary><b>Limites das travas</b></summary>

- As travas procuram sinais de restauração e atualização na janela e nos textos em português e inglês. Podem barrar telas comuns e podem deixar passar avisos em outro idioma, desenhados como imagem ou que surgem depois da leitura.
- No YouTube, Crunchyroll, Netflix e Prime Video os textos não contam, porque um título pode ter qualquer palavra. A janela continua sendo conferida.
- `controle` e `analogico` com `app_esperado` de um app baixado conferem só a janela, sem ler os textos.
- HOME, BACK, WAKEUP e SLEEP continuam disponíveis, menos durante a pausa.
- A pausa do app não controla outros programas que usem ADB.
- A janela de confirmação do Windows não impede um programa que controle a sua área de trabalho.

</details>

<details>
<summary><b>Compilar o app e pastas do projeto</b></summary>

No PowerShell 7.4 ou mais novo, rode `./painel/montar.ps1 CAMINHO`. O caminho é uma pasta com `jdk/<versão>/bin`, `bt/<versão>/` e `pl/<versão>/android.jar`. Usamos JDK 21, Build Tools 36 e API 35. Guarde fora do Git a chave criada em `painel/saida`: só ela atualiza o app já instalado.

`android_pilot/` base adaptada · `portal_mcp/` parte do Portal · `painel/` app · `apk-teste/` app de treino de vídeo · `extras/` driver Turnip · `testes/` testes

</details>

## Ajudar a testar e melhorar

- **Testar:** com o Claude Code, peça "um relatório de teste do Portal MCP" (`diagnostico(relatorio=true)`). Ele só lê, e é montado para deixar de fora número de série, IP, nome do Wi-Fi, contas e nomes de arquivo. Leia e cole numa [issue](https://github.com/juliosflores/portal-mcp/issues/new/choose).
- **Mexer no código:** o [CONTRIBUTING.md](CONTRIBUTING.md#em-português) explica o ambiente, como testar sem um Portal e como criar uma ferramenta.

## Feito com ajuda de IA

Boa parte do código, as traduções e esta página foram feitas com ajuda do Claude, uma IA. O dono decide o que entra e testa num Portal de verdade. O fundo de ondas do app foi feito com o ChatGPT. Pode haver erro, então os relatos ajudam.

## Créditos e licença

- O servidor é baseado no [android-mcp-server](https://github.com/minhalvp/android-mcp-server) (Apache-2.0).
- Os comandos de calibração vêm do [dualshock-tools](https://github.com/dualshock-tools/dualshock-tools.github.io) (MIT).
- O driver Turnip é do TheFloW, baseado no Mesa ([licença](extras/turnip/LICENSE-Mesa-MIT.txt)).

Este projeto usa a licença [Apache-2.0](LICENSE). Mudanças e avisos estão em [NOTICE](NOTICE).
