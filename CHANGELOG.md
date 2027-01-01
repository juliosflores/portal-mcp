# Mudancas

## 1.1.0-beta1 (versão de teste)
- MCP: `tela_de_teste` também abre as abas Início, Jogar e Controle do painel. Atividade continua só com o dono.
- App: "Antes de jogar" com nome em cima e valor grande embaixo, sempre em uma linha.
- App: o Tailscale não abre mais por cima do jogo quando o dono sai do painel logo depois de tocar nele.
- App: em Fora de casa, tocar no que não está instalado agora avisa, e quem usa só o PS5 desbloqueado vê o passo do endereço 100.x.
- `diagnostico` mostra a versão certa do app (dizia sempre 1.0.0).
- MCP: a porta guardada do Tailscale é a da conexão em uso, não a de um anúncio velho.
- `reconectar`: acha o Portal depois que ele troca de rede (o Android anuncia de novo com "(2)" no nome).
- App: Fora de casa pergunta o que fica ligado em casa (TV com Android, celular velho, Apple TV, PC ou só o PS5 desbloqueado) e mostra os passos.
- App: botão grande Jogar logo no Início, já em foco. O modo de brilho, que também se chamava Jogar, virou Modo jogo.
- App: botão Em casa, na aba Jogar. Pausa o Tailscale e abre o Remote Play direto pelo Wi-Fi. Se o Chiaki Portal estiver instalado, é ele
  que abre. Ainda não visto no Portal.
- App: no Chiaki Portal (github.com/juliosflores/chiaki-portal), com o jogo dentro do mesmo app, os botões viram Jogar e Consoles. O app público segue sem o jogo e sem internet.
- MCP: no Chiaki Portal o PC toca nas telas do jogo. As do painel continuam só do dono.
- MCP: `modo_filme`, `hora_de_dormir`, `historico_bateria`, `ajuste_app` e `tela_de_teste` usam as funções do app. Precisam do app novo. Calibrar,
  liberar a pausa e o histórico de pedidos continuam só do dono. Ainda não testado no Portal.
- MCP: `jogar` abre os consoles, os ajustes ou o jogo, só no Chiaki Portal.

Também nesta versão, só no servidor (PC). Testado apenas com adb de mentira, **não num Portal**.
- `diagnostico(relatorio=true)`: relatório de teste em inglês para colar numa issue, sem dado pessoal.
- `testar_cabo`: nova ferramenta, conta quedas do carregador.
- `pronto_para_jogar(fora_de_casa=true)`: app de Remote Play, Tailscale e o que o dono confere no PS5 e em casa.
- `ver_pasta(tamanhos=true)`: quanto cada subpasta ocupa.
- `testar_rede(ip="ps5")`: o PC acha o PS5 sozinho, sem o IP aparecer na conversa.
- `brilho` e `tempo_de_tela` sem valor agora só leem.
- Para quem contribui: CONTRIBUTING.md, modelo de PR, testes no GitHub Actions e a skill `melhorar-portal`.

## 1.0.0
- App em português, inglês, espanhol, francês, alemão, japonês, coreano, chinês, vietnamita e russo, pelo idioma do Portal.
  As traduções são de IA; correções são bem-vindas. Instalador e janela de confirmação também em inglês.
- App: tela de vibração, gatilhos (duro, de arma e pulsando) e movimento. O efeito do gatilho é desligado no fim. Conferida pelo dono.
- App: botões, quadros e janelas redesenhados, com ícone, relevo e resposta ao apertar. Vistos no Portal.
- App: tela Som, que mede o atraso do fone (clique contra clarão) e testa cada lado, e quadro do Bluetooth no Início. Sem teste com fone.
- App: teste do toque, para achar áreas mortas. Os itens da checagem abrem o lugar onde se resolve, e ela avisa quando o Wi-Fi está
  numa faixa dividida com radar. O teste do controle mostra os símbolos do Portal. Ainda não vistos no Portal.
- Guia avisa do pacote da Sony que, desativado, deixou donos presos no logo.
- App: modo Filme novo. Guarda brilho e tempo de tela, baixa o brilho (começa em 50%, você escolhe); ao desligar, ou se o
  Portal reiniciar, tudo volta. Oferece a economia do Android, desligar o Bluetooth e pausar o Tailscale. Economia real ainda não medida.
- App: aviso opcional quando a carga passa de 80%, e o nome e o número de cada botão no teste, mesmo os que não estão no desenho.
- App: canal do Wi-Fi, gasto da bateria por hora com a tela apagada, e botão que copia um relatório sem dado pessoal.
- App: mostra o erro do giro de antes da calibração e avisa quando o Portal reiniciou depois dela. Botões do Calibrar não saem mais cortados.
- Teste do controle: L1, L2, R1 e R2 redesenhados, com a forma de um gatilho de verdade. O L2 e o R2 enchem conforme o aperto e mostram a
  porcentagem. O teste de texto abre o teclado ao tocar, conta os caracteres e tem botão de limpar.
- MCP: `por_que_fechou` diz o motivo de cada fechamento de um app. Testado no Portal.
- MCP: `midia` pausa e pula sem ler a tela; `arrastar` leva o dedo de um ponto a outro; `enviar_arquivo` aceita pasta inteira e
  confere o espaço; `buscar_arquivo` guarda cópias com data. Testados no Portal, menos pular.
- MCP: `estado` mostra a saúde da bateria e `pronto_para_jogar` diz se o problema parece ser a rede ou o aparelho.
- Instalador com visual novo: o Portal desenhado mostra a etapa, com cabo quando precisa, quatro passos no topo e instruções em cartões.
  Corrigidos 12 defeitos, como a janela preta que piscava e mensagens que não diziam o que fazer. Não testado com cabo nem em PC sem Python.
- Driver Turnip do autor do Q-HEN em `extras/turnip`, com o passo a passo para o PPSSPP.
- O teste do controle guarda um giro por dia e, depois de uma semana, mostra como os analógicos estavam.
- Botão de idioma no topo: dez idiomas ou o mesmo do Portal. Testado no Portal em inglês e português.
- Tela Bateria e cabo: watts entrando ou saindo agora, média, gráfico e quantas vezes o carregador caiu. Vista no Portal, com o carregador ligado.
- Teste de som: cada lado toca um som mais fácil de localizar, com a luz do mesmo lado, e "É estéreo?" mostra se o aparelho junta os dois.
- MCP: o toque deixa de ser recusado em menu suspenso de app comum, como "Mais opções" do Chiaki. Vale quando o Android diz o dono do menu e a
  tela onde ele está preso; menu das Configurações, de atualização ou sem dono claro segue recusado. Testado no Portal.
- MCP: `criar_pasta` e `mover_arquivo`, testados no Portal. `ps5_na_rede` diz se o PS5 está ligado ou em repouso e `abrir_link` abre um
  vídeo direto. Testados com um PS5 ligado e com o YouTube.
- Guia curto para trocar ○ e ✕ em `docs/botoes.md`.
- A aba Controle agora é uma aba como as outras: L1 e R1 passam por ela. Os botões acendem no desenho, e dali abrem o teste completo,
  a vibração, a calibração e o toque.
- Jogar fora de casa: seis passos que mostram onde parou. O app confere internet, app de Remote Play e Tailscale; o que fica no PS5 e em
  casa você marca. Não testado fora de casa.
- Tela do som mostra o Portal com as ondas do lado que toca; bateria com gráfico preenchido; ícones próprios para recomeçar, atraso, lado e fone.
- Tocar no desenho do Portal com a porcentagem abre Bateria e cabo.
- Opção, desligada de fábrica, para segurar apps que abrem sozinhos quando o Portal acorda. Ainda não testada no Portal.
- Vibração e gatilhos: a tela agora usa o desenho do Portal. Ele treme com a vibração, os gatilhos enchem e a telinha vira um nível.
- Aba escolhida em azul, brilho embaixo do desenho do Portal, desenho de toque no lugar do relógio e itens de "Antes de jogar" com espaço entre eles.
- Seta de voltar no canto esquerdo das telas de teste e botões do topo arredondados, com o desenho em azul.
- Instalador com janela: dois cliques no `Instalar.cmd`, botões e uma frase para cada problema (cabo que só carrega, permissão, outro aparelho).
  Baixa o `uv` e o ADB sozinho, confere o SHA-256 e guarda na pasta do projeto. Para se houver outro ADB de versão diferente aberto.
- MCP: ação que deu certo não volta mais como erro quando só a leitura da tela falha, para a IA não repetir o toque. Toda ferramenta diz
  se só lê ou se mexe, e as instruções do servidor explicam o Portal (antes eram genéricas). `screenshot(regiao=...)` amplia um pedaço,
  `ver_pasta` filtra e limita, e erros de botão e de app listam o que vale.
- `testar_rede(demorado=True)`: mede 30 s, conta os engasgos e sugere outra faixa ou canal de Wi-Fi.
- `gravar_tela` (2 a 30 s, sem som) e `bluetooth` (fone conectado e codec). O Bluetooth ainda não foi visto com um fone.
- `estado` mostra o canal do Wi-Fi e, se existir, o espaço da partição `/sdcard/Extra` do Q-HEN.
- Página e guia de instalação em inglês, e formulários para ideias e problemas.

## 0.8.0
- `Instalar.cmd`: prepara o PC (ADB, registro no Claude, skill) e o Portal (cadastro e app). Pode rodar de novo. A parte do PC
  foi testada numa pasta limpa. `INSTALAR.md` é o roteiro para o Claude seguir a partir do GitHub.
- APK 0.7.0: tela Calibrar, com centro e alcance dos analógicos do DualSense interno. Provisória, sem comando para
  gravar. Comandos do projeto dualshock-tools (MIT). Usada num Portal: o centro melhorou
  (sobra de 5 a 7% para 1% e de 4 a 5% para 2%); o erro do giro foi de 15% para 6% e de 9% para 5%.
  Falta conferir se reiniciar desfaz.
- `diagnostico` mostra o modelo do controle Sony (no Portal testado, 054c:0ce6, o mesmo do DualSense).
- Teste de giro com a leitura crua de cada analógico. Mostra o contorno da volta, o erro médio, o lado
  mais curto e quanto sobra com ele solto. Antes o mostrador suavizava e pulava leituras. Conferido no Portal com a mão.

## 0.7.0
- `pronto_para_jogar`: uma checagem só de controles, bateria, calor, Wi-Fi, espaço, tempo de tela e rede. Conferida no Portal.
- Monitor do Windows com os botões Rede, Erros e Jogar.
- APK 0.6.0 refeito: ícone, fundo e ícones novos, abas Início, Jogar, Controle e Atividade (L1 e R1 trocam), modos Jogar,
  Filme e Economizar, checagem antes de jogar e gráfico da bateria de 24 horas, anotada a cada 15 minutos.
- Teste do controle com o Portal desenhado: o botão aparece apertado, o gatilho enche, o analógico inclina e um mostrador
  indica a posição. Conta quantos dos 16 botões já responderam. Conferido no Portal com L1 + A + B + baixo e o analógico esquerdo.
- O app não consegue ler o modo do USB Hub neste Android; a checagem pede para apertar um botão.
- Abas Jogar e Atividade ainda não conferidas no aparelho.
- `sequencia` conferida na tela de treino: seis botões em 1,7 s, na ordem.

## 0.6.1
- Mensagem de erro do ADB não mostra mais o IP nem o número de série.
- `testar_rede` separa queda da conexão de "o roteador não respondeu". Mudar o volume aparece como "Sistema" no painel.
- Toques e gestos só aceitam algarismos comuns na trava.
- APK (fontes): "Pausar" nunca libera se o prazo vencer na hora do toque; o teste de controle mostra o direcional do Portal;
  a hora de dormir deixa de valer depois de reiniciar.

## 0.6.0
- `tailscale` liga e desliga a VPN já instalada, e `reconectar(via="tailscale")` acha o Portal fora de casa. Conferido no Portal.
- `tempo_de_tela`: de 1 a 60 min sem uso até apagar. Não mexe na senha. Conferido no Portal.
- `brilho`, `testar_rede` (atraso até o roteador ou o PS5) e `erros_recentes` (apps que fecharam). Conferidos no Portal.
- `volume`: a leitura funciona. No Portal testado o Android aceita a mudança e a ignora; a ferramenta avisa em vez de fingir.
- `sequencia`: de 2 a 6 botões num envio só, em jogo declarado. Testada só com ADB simulado.
- APK 0.5.0 refeito: ícone e fundo novos, bateria, Wi-Fi, brilho, volume, tempo de tela, Tailscale, hora de dormir, atalhos,
  acesso por 1 hora, últimos pedidos e botão nos ajustes rápidos. Compila e assina. **Ainda não foi aberto num Portal.**
- O APK 0.3.1 continua compatível.

## Depois da 0.5.0
- Conferido no Portal por Wi-Fi: botão com `app_esperado` em 0,64 a 0,89 s, contra 3,25 s sem ele. O treino recebeu L1 + X
  (106 ms para 100 pedidos) e o analógico em 60%.
- Tela bloqueada aparece com esse nome em `estado` e nos avisos, em vez de "NotificationShade".

## 0.5.0
- Trava de restauração e atualização por palavras inteiras, com lista maior: "Redefinir tudo", "Inicializar", "Baixar e
  instalar", "Atualizar e reiniciar" e outras passavam. "Prof. Otávio" não é mais confundido com "FOTA".
- Textos de risco não travam mais YouTube, Crunchyroll, Netflix e Prime Video. Avisos do Android por cima continuam bloqueados.
- `controle` e `analogico` com `app_esperado` de um app baixado conferem só a janela, sem ler o texto da tela.
  Testado com ADB simulado. Falta medir no aparelho.
- KEYCODE_POWER fora da lista permitida.
- Compatível com o APK 0.3.1.

## 0.4.0
- Monitor de Windows com status, histórico de CPU, diagnóstico, quadros e vídeo.
- Assistente local de cadastro por USB e validação do MCP por stdio.
- Nova medição de apresentações de quadros, com descarte de histórico antigo.
- Toque por texto, espera de rótulos e uma leitura a menos por gesto com referência.
- Destino opcional por pacote, interrupção da digitação quando muda a janela e proteção de senhas.
- Compatível com o APK 0.3.1. Não requer reinstalação do painel.

## 0.3.1
- Movimento experimental do analógico esquerdo, botões opcionais e retorno ao centro na mesma chamada.
- Treino com medidor dos eixos e combinação anterior. Canal rápido para consultar a pausa.
- Estado em uma única consulta com IP e rede ocultos por padrão.
- Vídeo com histórico, mínimo, máximo e indicação de múltiplas superfícies.

## 0.2.1
- Painel com treino e medição do tempo de entrega de botões.
- Diagnóstico, texto Unicode, controle digital e busca sem acentos no snapshot.
- Leitura de tela com arquivo temporário exclusivo.
- Validado no Portal por Wi-Fi. A combinação L1 + X foi recebida por 348 ms para um pedido de 350 ms.

## 0.1.3
- Painel Android opcional com pausa local e registro do último pedido.
- Confirmação local no Windows para as quatro ações sensíveis. Removido o parâmetro confirmacao.

## 0.1.2
- Trava de entrada em Configuracoes e em telas com sinais de restauracao ou atualizacao.
- A janela e conferida antes e depois de uma leitura nova da tela. Testes com adb simulado.

## 0.1.1 - 31/12/2026
- Conferido no Portal: depuracao e conexao por Wi-Fi, e USB Hub nos dois sentidos (o Android voltou a ver o controle).
- Numero de serie saiu do codigo e foi para `serie.txt`, fora do git. Textos genericos, para o repositorio ser publico.

## 0.1.0 - 31/12/2026
- Primeira versao, em cima do android-pilot 0.2.0a3.
- Ferramentas do Portal: estado, video, apps, arquivos, USB Hub, Desempenho, conexao por cabo e Wi-Fi.
- Trava por lista fechada; comando livre ("shell") da base retirado.
- Conferido no Portal: estado, foto, toque, texto, tecla, abrir/fechar app, instalar/desinstalar, enviar/buscar arquivo,
  Desempenho liga/desliga, video de treino em 480p/720p/1080p (bateu) e YouTube em 1280x720.
