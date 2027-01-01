# Pedidos

Tudo o que foi pedido, de onde veio e em que pé está. **Ler no começo de cada sessão e atualizar no fim.** Pedido novo entra
aqui na hora, antes de começar a fazer.

Situação: **feito** (no código e testado no PC), **visto** (feito e conferido num Portal), **falta**, **não dá** (com o motivo).

## Do dono

| Pedido | Situação |
|---|---|
| MCP para a IA operar o Portal, por cabo e Wi-Fi | visto |
| Tailscale no app e no MCP | visto |
| Tela não apagar no meio do jogo, sem mexer na senha | visto |
| App bonito, no estilo do Portal, com ícones próprios | visto |
| Botões e analógicos aparecem apertados no desenho | visto |
| Calibrar os analógicos dentro do app (provisório) | visto |
| Instalador simples para Windows, com janela e botões | feito; falta testar com um Portal nunca cadastrado e num PC sem Python |
| Skill e guia para o Claude instalar e usar | feito |
| Modo Filme (esse é o nome), brilho inicial de 50% | visto; **falta medir** quanto economiza |
| Filme só com "Ligar", sem abrir outro app | visto |
| Gatilhos L1, L2, R1 e R2 mais bonitos; R2 não parecer menor | feito; falta o dono olhar |
| Teste de texto com teclado | visto |
| Botões de cima mais bonitos | visto |
| Tela de vibração mais bonita | visto parado; falta ver tremendo |
| App em outros idiomas, russo também | feito, 10 idiomas |
| Lugar para trocar o idioma no app | visto: foi para inglês e voltou |
| Bluetooth: fone, atraso do som | feito; falta testar com um fone |
| Som só de um lado não sai só de um lado | o dono ouviu os dois apitos do "É estéreo?": o Portal não junta os lados. Falta ele ouvir de novo os lados com o som novo, de preferência com fone |
| Melhorias do MCP por pesquisa | 8 da primeira rodada e 7 da segunda feitas; ver "Do MCP" |
| Driver Turnip no projeto, para o pessoal baixar | feito: `extras/turnip`; falta testar num jogo |
| Procurar pedidos em fóruns de vários países | feito em parte, ver abaixo |
| Página do GitHub mais bonita, com tudo o que o app faz | feita, no ar com a 1.0 |
| Versão 1.0 no GitHub, com instalador em destaque | feito: no ar em 01/01/2027, mesmo APK que o dono instalou |
| Post no GBAtemp para as pessoas conhecerem e mandarem ideias | feito em 01/01/2027: [tópico](https://gbatemp.net/threads/release-portal-mcp-1-0-0-test-and-tune-a-playstation-portal-running-android-q-hen.688294/), esperando a aprovação do moderador. Falta olhar as respostas |
| Olhar todas as telas e melhorar os ícones do que é novo | em andamento |
| Contador de downloads na página | feito |
| Mais ferramentas no MCP para as funções do app, e relatório de teste | feito, sem testar num Portal; tabela em `COBERTURA.md` |
| Facilitar testar, contribuir e mandar commit; skill atualizada | feito no ramo `mais-ferramentas`: CONTRIBUTING, modelo de PR, testes no GitHub Actions e skill `melhorar-portal`; falta publicar |
| Menu suspenso de app comum era recusado (Chiaki) | visto: o toque abriu a tela Settings do Chiaki |
| R1 pulava a aba Controle e a passagem ficava diferente | visto: o R1 passa por Jogar, Controle e Atividade. Próxima versão: centralizar a frase da aba |
| Instalador com desenho bonito, usando o ChatGPT como guia | feito e visto no PC |
| Parte em inglês no GitHub | feito: a página abre em inglês, com link para português; notas da 1.0 nas duas línguas em `docs/divulgacao/notas-1.0.0.md` |

## Dos fóruns

| Pedido | Onde | Situação |
|---|---|---|
| Bateria some em espera: normal ou defeito? | [Ruliweb](https://bbs.ruliweb.com/ps/board/300421/read/31078959), 26 comentários | feito: gasto por hora com a tela apagada |
| Parar a carga em 80% | [Ruliweb](https://bbs.ruliweb.com/ps/board/300421/read/31075536) | feito como aviso. Cortar a carga exige root |
| Carga lenta, cabo ruim | [oficina no Japão](https://kikuchi-repair.jp/column/2026/10/12/), [TechRadar](https://www.techradar.com/gaming/the-playstation-portal-has-been-my-favorite-ps5-accessory-since-it-launched-here-are-8-ways-sony-could-make-a-new-version-even-better) | feito: tela Bateria e cabo |
| App de jogo abre sozinho ao acordar | [Portal Launcher](https://github.com/kyozxx/Portal-Launcher#optional) | feito, desligado de fábrica; falta ver no Portal |
| Atraso e engasgos no jogo pela rede | [Reddit](https://old.reddit.com/r/PlaystationPortal/comments/1rlnrn3/super_frustrated/) | feito: teste de 30 s, canal e dica de faixa |
| É a rede ou é o aparelho? | mesma oficina no Japão | visto: `pronto_para_jogar` diz a causa mais provável |
| Jogar fora de casa não conecta | [EOL](https://www.elotrolado.net/hilo_playstation-portal_2478808_s8600), [Clien](https://www.clien.net/service/board/park/19032001), cerca de 8 pessoas | feito: tela "Fora de casa", na aba Jogar; falta ver no Portal e testar na rua |
| Quanto tempo a bateria ainda dura | [DTF](https://dtf.ru/playstation/5243156-obzor-playstation-portal-gemepad-s-ekranom), [Hatena](https://babblegum.hatenablog.com/entry/2026/06/18/144820) | feito: "Antes de jogar" mostra quanto ainda dura |
| O analógico piorou com o tempo? | [EOL](https://www.elotrolado.net/hilo_playstation-portal_2478808_s8800), [DTF](https://dtf.ru/flood/2516076-moi-vyvody-o-ps-portal) | feito: guarda um giro por dia e compara com o primeiro; falta ver depois de uma semana |
| PS5 ligado, em repouso ou fora da rede | [EOL](https://www.elotrolado.net/hilo_playstation-portal_2478808_s8600), [DTF](https://dtf.ru/flood/2516076-moi-vyvody-o-ps-portal) | visto: `ps5_na_rede` achou o PS5 ligado; falta ver em repouso. Acordar fica com o app de Remote Play |
| Liga sozinho no carregador e fica ligado | [ResetEra](https://www.resetera.com/threads/playstation-portal-has-a-pretty-obnoxious-design-flaw.1498813/), 2 pessoas | falta estudar: apagar a tela exige permissão forte |
| Mais qualidade de imagem no Remote Play | [Bilibili](https://www.bilibili.com/video/BV1QXHx6EETf/), [portal-boost](https://github.com/Talgold3/portal-boost/issues) | não aqui: já há projetos próprios para isso |
| Fone Bluetooth com atraso | [Reddit](https://old.reddit.com/r/PlaystationPortal/comments/1t1r8iy/) | feito: tela Som; falta testar com fone |
| Analógico torto ou com folga | [Reddit](https://old.reddit.com/r/PlaystationPortal/comments/1thybqi/) | visto: teste de giro e Calibrar |
| Gatilhos adaptativos funcionando | [Q-HEN #4](https://github.com/TheOfficialFloW/Q-HEN/issues/4), [PS5Upload #1435](https://github.com/phantomptr/ps5upload/issues/1435) | visto: três efeitos no teste |
| Relatório pronto para pedir ajuda | [PS5Upload #1435](https://github.com/phantomptr/ps5upload/issues/1435) | feito: Copiar relatório |
| Textos em inglês | [PS Portal Console #4](https://github.com/Axixi2233/psportal-console/issues/4) | feito: app, página e guia |
| Aviso do pacote que trava no logo | [PS Portal Console #3](https://github.com/Axixi2233/psportal-console/issues/3) | feito: no guia |
| Espaço de `/sdcard/Extra` | [Q-HEN](https://github.com/TheOfficialFloW/Q-HEN#extra-storage-partition-sdcardextra) | feito no MCP |
| Ver o que o botão PS manda | [Ruliweb](https://bbs.ruliweb.com/ps/board/300001/read/2366165), 32 votos | feito: o teste mostra nome e número |
| Escolher o que o botão PS faz | mesmo link | falta estudar: exige permissão de acessibilidade, que é forte |
| Trocar ○ e ✕ | [blog da PlayStation no Japão](https://blog.ja.playstation.com/2024/06/18/20240618-psportal/comment-page-1/) | feito: `docs/botoes.md`. No sistema todo não dá sem root |
| Instalar APK pelo celular | [PS Portal Console](https://github.com/Axixi2233/psportal-console) | não dá neste app: ele não pede acesso à internet de propósito |
| Touchpad no teste | Japão e Coreia | não dá: no Android a tela não vira touchpad para o app |
| Tela OLED, bateria maior, carga rápida | TechRadar | não dá: é do aparelho |

## Do MCP

| Melhoria | Situação |
|---|---|
| Dizer por que um app fechou (memória, travamento, erro) | visto: `por_que_fechou` |
| Pausar e pular vídeo sem ler a tela | visto: `midia` pausou e continuou o YouTube; falta pular |
| Arrastar de um ponto a outro | visto: `arrastar` |
| Mandar pasta inteira, conferindo o espaço | testado no Portal: a pasta foi e voltou idêntica |
| Cópia dos saves com data | a cópia com data funcionou com uma pasta; falta testar com um save de verdade |
| Saúde da bateria | visto em `estado` |
| Nunca desligar o pacote que trava no logo | feito: teste garante a recusa |
| Analógico direito | falta: exige criar um controle virtual, que o jogo pode ver como jogador 2 |
| Abrir um vídeo direto | visto com o YouTube: `abrir_link`; falta Crunchyroll e Netflix |
| Criar pasta, mover e renomear | visto: `criar_pasta` e `mover_arquivo` |
| Jogar o PS5 logo no Início, em destaque | feito; falta ver no Portal |
| Jogar fora de casa sem ter PC ligado em casa | feito: passos para TV, celular velho, Apple TV, PC e PS5 desbloqueado; falta ver no Portal |
| Tamanho de cada app | não dá por enquanto: o Android do Portal não entregou a conta (`dumpsys diskstats` veio sem os apps em 01/01/2027) |

## Onde já foi procurado

- **Lidos em 01/01/2027, segunda rodada:** DTF e Habr (Rússia), EOL (Espanha), ResetEra, Hacker News, Clien (Coreia), SMZDM e Bilibili
  (China), Hatena (Japão).
- **Lidos:** Reddit, Ruliweb (Coreia), GitHub (Q-HEN, Portal Launcher, PS5Upload, PS Portal Console e outros), Logic-Sunrise (França),
  Yahoo Chiebukuro e oficina no Japão, TechRadar, Notebookcheck.
- **Recusaram acesso:** 5ch, Kakaku, Bahamut, PTT, DCInside, Zhihu, GBAtemp, 4PDA, XDA, Quasarzone. O 4PDA tem um
  [tópico longo do Portal](https://4pda.to/forum/index.php?showtopic=1082486&st=1980) que só dá para ler à mão.
- **Nada sobre o Android no Portal na busca:** NGA, Tieba, V2EX, A9VG, Qiita, note.
- **Repetir em fevereiro de 2027:** o Android no Portal saiu em 29/12/2026 e quase ninguém tinha escrito sobre ele ainda.
