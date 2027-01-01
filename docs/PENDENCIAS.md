# Pendencias

- [ ] 1.1.0-beta1: instalar o APK publicado num Portal sem o Chiaki Portal; ver Em casa, Fora de casa, e as ferramentas que comandam o app.
- [ ] Chiaki Portal (github.com/juliosflores/chiaki-portal, AGPL): pendencias la.
      Botao Em casa: ver se cabe no topo da aba Jogar e se o Tailscale pausa.
- [x] APK 0.6.0 instalado; tela inicial e teste do controle conferidos no Portal.
- [ ] No APK 0.6.0, ver as abas Jogar e Atividade (o MCP nao toca na tela principal) e tocar com a mao: L1/R1, foco, modos,
      brilho, hora de dormir, Tailscale e botao nos ajustes rapidos.
- [x] Botoes fisicos no teste do controle: 12 de 16 responderam. Faltam Create, Options, L3 e R3.
- [x] Calibrar com a mao: o centro melhorou.
- [x] Giro depois da calibracao: esquerdo de 15% para 6%, direito de 9% para 5%.
- [ ] 1.0.0 no Portal: relatorio copiado, gasto em espera (precisa de uma hora com a tela apagada), movimento depois do teste
      de gatilho, um idioma que nao seja portugues, e botoes do Calibrar inteiros.
- [ ] Visual novo no Portal: fotografar Inicio, Jogar, Atividade, janela do Filme, Controle, Testar, Calibrar, Som e Toque; procurar
      texto cortado e icone torto. Foi medido so por estimativa de largura no PC.
- [ ] Som com fone sem fio: o clique e o clarao batem, o lado certo toca, e o quadro do Bluetooth mostra o nome. Toque: a grade inteira acende.
- [ ] `bluetooth` com um fone ligado.
- [ ] No Portal: trocar o idioma e voltar; Bateria e cabo com o carregador; "nenhum app abre sozinho" com o Portal Launcher instalado.
- [x] Consumo no Crunchyroll, fora da tomada, trechos de ~1 min (medida curta, oscila): brilho 255 gastou de 4,0 a 4,8 W; brilho 128,
      com o processador limitado, 3,3 W. Com o brilho igual, limitar o processador rendeu pouco e exige root: nao entra no app.
- [ ] Modo Filme: medir fora da tomada, mesmo video e mesmo tempo, com e sem; ver se a economia do Android mantem 1920x1080 sem travar;
      reiniciar com ele ligado e conferir se brilho e tempo de tela voltam.
- [ ] Aviso de 80%: ver chegar de verdade.
- [ ] Conferir se reiniciar o Portal desfaz a calibracao.
- [ ] Instalador: cadastro de um Portal novo pelo cabo, e um PC que nunca teve Python (aqui o uv achou o do Windows).
      Pasta limpa sem uv e download do ADB foram testados em 01/01/2027.
- [ ] Ver se o grafico da bateria continua depois de reiniciar o Portal.
- [ ] Volume: pelo adb fica preso. Ver com o dono se os botoes fisicos e a barra do app mudam.
- [ ] `sequencia` num jogo de verdade (na tela de treino ja foi).
- [ ] `reconectar(via="tailscale")` com o PC fora da rede de casa.

- [ ] Conferir no Portal o `reiniciar`. Ate aqui so com adb de mentira; o dono tem que estar por perto.
- [x] Acentos via painel e colagem em EditText, conferidos no Portal.
- [ ] Validar analógico esquerdo e botões digitais em jogos individuais. A tela de treino já confirmou duração e combinação.

- [x] Botão com `app_esperado` medido na tela de treino: cerca de 0,7 s.
- [ ] Testar botão num jogo de verdade.
- [ ] Analógico direito. O painel mede Z/RZ, mas o MCP só envia X/Y.

## Ferramentas novas do MCP (só com adb de mentira)

- [ ] `diagnostico(relatorio=true)` num Portal: conferir o formato da versão do Q-HEN (`dumpsys package com.qhen`), se alguma linha sai
      "not reported" à toa, e ler o relatório inteiro procurando dado pessoal.
- [ ] `ver_pasta(tamanhos=true)`: ver se o `du` do Portal aceita `-d 1` e se dá erro em `/sdcard` por causa de `/sdcard/Android`.
- [ ] `testar_cabo` por Wi-Fi com o carregador da tomada, mexendo no cabo.
- [ ] `testar_rede(ip="ps5")` e `pronto_para_jogar(fora_de_casa=true)` com um PS5 e o Chiaki.
- [ ] Ver o primeiro teste do GitHub Actions passar depois do push.

## Precisa de mudança no app (não dá só pelo PC)

- [ ] Ler o gráfico de 24 h da bateria e o gasto em espera (ficam nas preferências do app; o `Canal` teria que entregar).
- [ ] Marcar a hora de dormir e ligar o alerta de 80% a pedido do PC.
- [ ] Ligar e desligar o modo Filme com a devolução dos ajustes.
- [ ] Watts ao vivo, como na tela Bateria e cabo (o PC não lê a corrente pelos comandos liberados).
- [ ] Resultado do teste do controle (botões que responderam, erro do giro) para entrar no relatório.
- [ ] Trocar o idioma do app a partir do PC, para quem confere traduções. Existe `cmd locale` no Android; falta decidir e testar num Portal.

