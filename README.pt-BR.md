<img src="painel/arte/icone-pequeno.png" width="96" alt="">

# Portal MCP

[English](README.md) · **[⬇ Baixar](https://github.com/juliosflores/portal-mcp/releases/latest)** · [Ideias e problemas](https://github.com/juliosflores/portal-mcp/issues/new/choose)

Controle um PlayStation Portal com Android e Q-HEN pelo Claude Code. O servidor MCP roda no PC e usa ADB para ler a tela, abrir apps, enviar arquivos e consultar informações de vídeo. O projeto não instala Android nem Q-HEN.

## Downloads da 1.0.0

[Servidor, monitor e instalador para Windows](https://github.com/juliosflores/portal-mcp/releases/download/v1.0.0/portal-mcp-1.0.0.zip) · [APK 1.0.0](https://github.com/juliosflores/portal-mcp/releases/download/v1.0.0/Portal-MCP-1.0.0.apk) · [Hashes SHA-256](https://github.com/juliosflores/portal-mcp/releases/download/v1.0.0/SHA256-1.0.0.txt)

O `Instalar.cmd` baixa o APK e confere o SHA-256 sozinho. Para conferir à mão, use `Get-FileHash .\Portal-MCP-1.0.0.apk` no PowerShell e compare com o arquivo de hashes.

O APK é uma versão de teste assinada pelo projeto e atualiza o anterior por cima. A tela inicial, o teste do controle, a calibração e o teste de vibração e gatilhos foram usados num Portal; as abas Jogar e Atividade ainda não foram conferidas.

## Instalar com o Claude

Cole no Claude Code, no Windows:

> Leia https://github.com/juliosflores/portal-mcp/blob/main/INSTALAR.md e instale o Portal MCP para mim.

Sem o Claude: baixe o [ZIP](https://github.com/juliosflores/portal-mcp/releases/download/v1.0.0/portal-mcp-1.0.0.zip), extraia numa pasta permanente e dê dois cliques em `Instalar.cmd`. Uma janela com botões baixa o que falta, acha o Portal no cabo e instala o app.

## Instalação manual no Windows

1. Instale Python 3.12 ou mais recente com Tcl/Tk, Android Platform Tools (`adb`) e `uv`. Para usar o agente, instale também o Claude Code. Extraia o ZIP numa pasta permanente. Abra o PowerShell na pasta de `iniciar.py`.
2. Prepare as dependências e teste o servidor local, sem acessar o aparelho.

```powershell
uv sync --frozen --no-build
.venv/Scripts/python.exe configurar.py --local
```

3. No primeiro cadastro, conecte um único Portal via cabo, selecione USB-C no Q-HEN e autorize a depuração apenas no seu PC. O comando abaixo verifica o modelo e a identidade e cria o arquivo privado `serie.txt`. Ele recusa cadastros ambíguos e preserva arquivos existentes.

```powershell
.venv/Scripts/python.exe configurar.py --vincular
```

4. Para testar um aparelho já cadastrado pelo cabo ou Wi-Fi, use `.venv/Scripts/python.exe configurar.py`. Confira também se o painel está pausado. Não publique `serie.txt`.
5. Para usar o Claude Code, registre uma vez e abra uma nova sessão.

```powershell
claude mcp add -s user portal -- "$PWD/.venv/Scripts/python.exe" "$PWD/iniciar.py"
```

**Atualização** — Preserve `serie.txt` e, se compilar o APK, a chave em `painel/saida`. Atualize a pasta registrada, rode `uv sync --frozen --no-build` e abra uma nova sessão do Claude Code. O monitor também precisa ser reaberto.

## Monitor de Windows

Dê dois cliques em `Monitor.cmd` depois de preparar o ambiente e cadastrar o Portal. O monitor consulta o MCP local diretamente. Não precisa abrir o Claude. Pressione F5 para atualizar. Se marcar a atualização a cada 10 segundos, uma recusa interrompe o temporizador. A linha do gráfico registra até 60 amostras de temperatura da CPU, em ordem de coleta. O histórico termina quando a janela fecha.

Os botões **Diagnóstico**, **Quadros** e **Vídeo** leem informações do aparelho. Não mandam toques, não instalam nada e não gravam capturas. O nome do app na tela pode aparecer. Para ver o monitor com dados de exemplo, use `.venv/Scripts/python.exe monitor.py --demo`.

## Painel opcional para o Portal

O app funciona sozinho, sem PC e sem IA:

- Teste do controle no desenho do Portal, com calibração **provisória** dos analógicos.
- Teste de vibração, gatilhos, movimento, toque na tela e som (atraso do fone e os dois lados). Toque e som ainda não foram conferidos num Portal.
- Checagem antes de jogar: controles, bateria, calor, Wi-Fi com canal, espaço e tempo de tela.
- Modo Filme: baixa o brilho, abre o Crunchyroll e devolve os ajustes depois. A economia real ainda não foi medida.
- Aviso de 80% de carga, hora de dormir, botão do Tailscale e gráfico da bateria de 24 horas.

Instale o APK Portal MCP no Android 13 ou posterior e abra uma nova sessão do Claude. O servidor detecta o painel ao iniciar o uso. O app mostra a categoria e a hora do último pedido, sem gravar o texto digitado ou capturas. A indicação “Permitido” descreve a permissão local e não garante conexão contínua nem sucesso do comando.

Toque em **Pausar acesso** para bloquear novos comandos e leituras desta versão. Para voltar, toque em **Liberar acesso** no próprio Portal. A pausa persiste ao fechar o app. Ela não cancela uma ação em curso, não impede a descoberta do aparelho e não controla outros clientes ADB ou sessões antigas. Sem o APK, o servidor funciona sozinho.

Para compilar localmente, use PowerShell 7.4+, execute `./painel/montar.ps1 CAMINHO` e aponte para uma pasta com `jdk/<versão>/bin`, `bt/<versão>/` e `pl/<versão>/android.jar`. Usamos JDK 21, Build Tools 36 e API 35. Guarde a chave de teste gerada em `painel/saida` fora do Git. Para atualizar o APK, use a mesma chave.

## Teste rápido do painel Android 0.3.1

1. Peça “Rode o diagnóstico do Portal”. Confira a versão do PC e do painel, a conexão e os recursos de controle.
2. Abra “Treino de botões, analógicos e texto” no APK ou peça ao Claude para chamar `treino`.
3. Peça “Escreva Olá, João! no campo de teste”. O recurso Unicode substitui a área de transferência do Portal. Não use senhas nem dados pessoais. Aceita uma linha de até 3072 bytes UTF-8 em campo EditText comum com foco, sem limpeza automática. Alguns apps recusam colagem.
4. Experimente `controle(botoes=["L1", "X"], duracao_ms=350)`. A tela mostra os botões recebidos e o intervalo medido pelo app. O controle envia de um a quatro botões digitais por 20 a 2000 ms. Alguns jogos exigem um controle físico.
5. Experimente `analogico(x=-40, y=70, duracao_ms=300, botoes=["L1", "X"])`. O eixo X vai da esquerda (−100) à direita (+100). Y vai de cima (−100) para baixo (+100). O movimento começa antes dos botões e o Android envia o centro depois de soltá-los. Os botões são opcionais. A duração aceita vai de 40 a 1500 ms. Para centralizar, use `analogico(x=0, y=0)`.
6. Peça `snapshot(buscar="botoes")`. A busca ignora acentos e maiúsculas e preserva as referências da tela. Voltar encerra o treino.

O painel Android é necessário para colar Unicode e abrir a tela de treino. A combinação de botões depende do suporte do Android, que você pode conferir em `diagnostico`. A verificação da tela antes de cada comando adiciona latência.

### Localizar sem repetir comandos

- `snapshot(buscar="continuar", aguardar_segundos=10)` aguarda o texto visível, sem repetir a ação anterior. A última leitura pode terminar depois do prazo.
- `tap(texto="Continuar", app_esperado="org.exemplo.app")` exige um resultado visível, único e habilitado. Use o pacote real retornado por `apps`. A busca ignora acentos e maiúsculas.
- `app_esperado` é opcional em `tap`, `swipe`, `type`, `key`, `controle` e `analogico`. Quando informado, o MCP recusa outro pacote no primeiro plano. Digitação, limpeza e envio exigem um campo comum em foco. Se a janela mudar durante a digitação, a sequência para. O que já foi enviado pode permanecer no campo.

O toque por referência usa uma leitura nova para localizar e validar a ação. No treino por Wi-Fi, duas chamadas por versão deram média de 5,56 s na 0.3.1 e 3,20 s na 0.4.0. O resultado depende do aparelho e da tela.

### Usar fora de casa

Com o Tailscale instalado e com a conta aberta no Portal e no PC, peça uma vez, em casa, para ligar o Tailscale. O MCP anota o endereço em `tailscale.txt`, fora do Git. Fora de casa, `reconectar(via="tailscale")` usa esse endereço. A Depuração por Wi-Fi do Android desliga ao trocar de rede e volta com outra porta: nesse caso, leia a porta na tela do Portal e use `reconectar(via="tailscale", porta=...)`.

### Como interpretar o treino

O painel exibe X/Y e Z/RZ recebidos. O MCP envia apenas X/Y, correspondentes ao analógico esquerdo. O tempo no app mede o intervalo entre eventos, enquanto o tempo total da chamada inclui a verificação da tela. Em dois testes por versão no Wi-Fi, o botão A de 150 ms levou em média 5,69 s na 0.2.1 e 3,32 s na 0.3.1. Essas medições não garantem desempenho em jogos. O retorno ao centro pode demorar mais que o solicitado. Depois de falha ou desconexão, confira o estado antes de mandar outra ação.

### Estado e vídeo

`estado()` reúne as leituras em uma consulta e omite IP e nome do Wi-Fi. Use `estado(incluir_rede=True)` só se precisar compartilhar esses detalhes. O painel consulta a pausa em um canal local rápido e mantém compatibilidade com o canal anterior.

`video(segundos=25)` informa mudanças de tamanho, mínimo, máximo e número de leituras com uma única superfície identificada. Mede o recorte que a camada apresenta e a área que ocupa na tela. Não confirma a resolução original do stream. Superfícies simultâneas são separadas. Apps com TextureView podem não mostrar nenhuma.

### Cadência dos quadros

`quadros(segundos=3)` compara as apresentações novas de uma camada durante 1 a 10 segundos. Prefere uma SurfaceView. A opção `janela=True` mede a janela do app, incluindo menus, cursor e animações. O valor em Hz indica a frequência de atualização da tela. Os FPS são estimados entre a primeira e a última apresentação nova. O intervalo p95 indica o tempo até o qual chegaram 95% dos intervalos entre quadros. Se não houver dados suficientes ou o histórico for sobrescrito, o MCP não estima a taxa.

A leitura não mede a taxa original de um arquivo, a taxa do servidor de streaming ou a latência do controle. O Android pode não apresentar estatísticas úteis em certas camadas.

## Limites da proteção na versão 1.0.0

O MCP bloqueia toques, gestos, digitação e teclas de ação em todo o app Configurações do Android. Em outros apps, procura sinais de restauração e atualização na janela, nos identificadores e nos textos em português e inglês. Nos apps YouTube, Crunchyroll, Netflix e Prime Video, os textos não contam, porque títulos podem ter qualquer palavra; janela e identificadores continuam valendo. `controle` e `analogico` com `app_esperado` de um app baixado conferem só a janela em foco, sem ler os textos. A entrada também é recusada se a janela mudar durante a leitura ou se a verificação falhar. Sem app de destino, HOME, BACK, WAKEUP e SLEEP continuam disponíveis. A pausa do painel também bloqueia essas teclas.

A verificação acrescenta tempo a cada comando. Pode bloquear telas comuns e pode deixar passar avisos desenhados como imagem, em outros idiomas ou exibidos após a última leitura. Foi testada com ADB simulado. Acompanhe o uso e evite telas de manutenção. Instalar APKs, remover apps, reiniciar e ativar a depuração por Wi-Fi exigem confirmação no Windows em até 60 segundos. Sem janela ou sem resposta, o comando é recusado. A janela não impede automação por programas com controle da área de trabalho.

O servidor não precisa de acesso à nuvem para falar com o Portal. O cliente de IA pode enviar ao modelo capturas, textos e resultados das ferramentas. Evite exibir dados pessoais durante o uso.

## Como usar
1. Cabo no PC e, no Portal, tocar em "USB Hub" ate aparecer "USB-C" (os controles param enquanto isso).
2. Abrir uma sessao nova do Claude e pedir: "como esta o Portal?", "abre o YouTube no Portal", "qual a resolucao desse video?".
3. No fim: "volta os controles do Portal".

Sem cabo: com a "Depuracao por Wi-Fi" ligada no Portal, na mesma rede, o Claude conecta sozinho e os controles seguem funcionando.

## O que faz
| Assunto | Ferramentas |
|---|---|
| Controle | `controle`, `analogico`, `treino`, `diagnostico` |
| Tela | `snapshot`, `screenshot`, `gravar_tela` (até 30 s), `tap`, `swipe`, `type`, `key` |
| Jogos | `sequencia` (2 a 6 botões seguidos, em app baixado) |
| Ajustes | `brilho`, `volume`, `tempo_de_tela`, `tailscale` |
| Problemas | `pronto_para_jogar` (checagem única antes de jogar), `testar_rede` (atraso na rede da casa; `demorado=True` mede 30 s e conta os engasgos), `erros_recentes` (apps que fecharam) |
| Apresentação | `quadros` (FPS da camada e intervalos de apresentação) |
| Situação | `estado` (bateria, temperatura, espaco, Wi-Fi com canal, app), `bluetooth` (fone conectado e codec), `video` (medidas da camada de vídeo) |
| Apps | `apps`, `abrir_app`, `fechar_app`, `instalar_apk`*, `desinstalar_app`* |
| Arquivos | `ver_pasta`, `enviar_arquivo`, `buscar_arquivo` (so em /sdcard, nunca por cima de outro) |
| Q-HEN | `usb_hub`, `desempenho` |
| Conexao | `reconectar`, `ligar_depuracao_wifi`*, `reiniciar`* |

\* So com o sim do dono.

## Seguranca
Projeto pessoal, sem garantia e sem ligacao com a Sony ou com o autor do Q-HEN.
So roda comandos de uma lista fechada (`portal_mcp/guarda.py`). Gravar sistema, root e fastboot nao existem aqui.

## Pastas
`android_pilot/` base adaptada · `portal_mcp/` parte do Portal · `apk-teste/` app de treino de vídeo · `painel/` app auxiliar · `testes/`

Derivado de [android-mcp-server](https://github.com/minhalvp/android-mcp-server), Apache-2.0. Mudancas em `NOTICE`.
