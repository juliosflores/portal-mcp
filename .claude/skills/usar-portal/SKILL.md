---
name: usar-portal
description: Operar o PlayStation Portal do dono pelo MCP "portal" - ver a tela, abrir app, medir a qualidade do video, mandar arquivo, instalar APK, voltar os controles. Use quando o dono disser "mexe no Portal", "abre X no Portal", "o video esta em quantos p?", "o Portal nao aparece", "os controles do Portal pararam", "instala esse APK no Portal", "esta pronto pra jogar?", "o jogo esta travando no Portal", "faz um relatorio de teste do Portal", "o cabo/carregador esta ruim?", "o que esta enchendo o Portal?", "da pra jogar fora de casa?", "liga o Tailscale do Portal", "nao deixa a tela apagar", "calibra o analogico", "o giro esta torto".
---

1. `estado`. Nao apareceu: pedir cabo + "USB Hub" ate "USB-C", ou "Depuracao por Wi-Fi" ligada.
2. Se ha video tocando ou app aberto, avisar o dono antes de tomar a tela. Antes de `jogar`, `tela_de_teste`, idioma ou instalar: tirar a foto, OLHAR e so entao agir; "Portal MCP" na frente pode ser o jogo do PS5 (ja derrubou uma partida).
3. `snapshot` para ler a tela e tocar por `ref`; `screenshot` so quando o texto nao basta.
4. Qualidade do video: `video` com `segundos: 25`, porque o streaming comeca baixo e sobe.
5. Controles ou luz parados = USB Hub em USB-C. Com Wi-Fi: `reconectar(via="wifi")`, depois `usb_hub("DualSense")`.
6. Instalar, desinstalar, reiniciar, ligar depuracao: mostrar o que vai acontecer, esperar o sim dele, deixar o dono responder a janela do Windows sem automatizar.
7. `diagnostico` confere versões e comandos. `treino` abre a tela de teste. `controle` aceita de um a quatro botões.
8. `type` com acentos substitui a área de transferência do Portal. Avisar antes e nunca enviar segredos.
9. `analogico` envia X/Y em porcentagem com botões opcionais. Não prometer tempo real. Verificar no treino antes de usar em jogo.
10. Prefira `app_esperado` com o pacote exato. Em jogo, sempre: sem ele cada botão espera uns 3 s. Use `snapshot(buscar="...", aguardar_segundos=10)` para esperar uma mudança sem repetir o toque.
11. `quadros` mostra a cadência da camada ou da janela. Não confundir com os FPS do arquivo original.
12. "O PS5 esta travando": `testar_rede(demorado=True)` (30 s, conta engasgos e ve o canal) e `testar_rede(ip do PS5)`; comparar com o Tailscale desligado antes de culpar ele.
13. "O app fechou sozinho": `por_que_fechou`; todos de uma vez: `erros_recentes`. Pausar filme: `midia`. Cópia dos saves: `buscar_arquivo(com_data=true)`.
14. "Esta pronto pra jogar?": `pronto_para_jogar`. Pelo cabo sempre acusa os controles; passar para Wi-Fi e por o USB Hub em DualSense.
15. Menu ou combo em jogo: `sequencia`, com `app_esperado`. Conferir a tela depois.
16. Fora de casa: `reconectar(via="tailscale")`. Se a porta mudou, o dono le na tela da Depuracao por Wi-Fi.
17. "O analogico esta torto", "calibra o controle": o dono faz na tela, em Controle > Calibrar (app 0.7.0+); o PC nao toca nela.
    USB Hub em DualSense. Comparar o erro do giro antes e depois. E provisorio: reiniciar desfaz. Nunca gravar permanente.
18. "Grava a tela": `gravar_tela` (ate 30 s, sem som; avisar antes). "O fone conectou?": `bluetooth`. Vibracao e gatilhos: o dono testa em
    Controle > Vibracao e gatilhos (app 1.0.0+).
19. "Relatorio de teste", "quero ajudar a testar", abrir issue: `diagnostico(relatorio=true)`. So le, sai em ingles e sem dado pessoal.
    Mostrar ao dono e deixar ele publicar; nunca abrir issue sem o sim dele. Nao completar com serie, IP, nome de rede ou arquivo.
20. Cabo ou carregador ruim: `reconectar(via="wifi")`, avisar e pedir para mexer no cabo, `testar_cabo(segundos=30)`.
21. "Espaco acabando": `ver_pasta("/sdcard", tamanhos=true)`, depois descer na maior. Nada e apagado por aqui.
22. "Vou jogar fora de casa": `pronto_para_jogar(fora_de_casa=true)` e repassar o que so o dono confere.
23. Ping ate o PS5 sem saber o IP: `testar_rede(ip="ps5", demorado=true)`.
24. Antes de mudar, `brilho()` e `tempo_de_tela()` sem valor so leem; anotar e devolver depois. Modo Jogar do app = brilho 100 e tela 30 min;
    Economizar = brilho 30 e 1 min. Filme: `modo_filme(ligar=true)` guarda e devolve os ajustes sozinho.
25. Jogar no PS5 (so com o Chiaki Portal, o app com o jogo dentro: github.com/juliosflores/chiaki-portal): avisar o dono; `pronto_para_jogar`; `jogar("consoles")` ou `jogar("jogar")`. Ajustes do jogo:
    `jogar("ajustes")`, `snapshot` e `tap`. Com a imagem em movimento o `snapshot` falha: usar `screenshot` e `controle`, sempre com
    `app_esperado="org.portalmcp.painel"`. Menu do jogo: `controle(["THUMBL","THUMBR","L1","R1"])`.
26. "Pausa daqui a meia hora": `hora_de_dormir(30)`. "Quanto gastou a bateria?": `historico_bateria`. Aviso de 80%, idioma e apps que abrem
    sozinhos: `ajuste_app`. Som, toque, vibracao, fora de casa, cabo: `tela_de_teste` abre, o dono testa. Precisam do app 1.1.0+.
    Calibrar e liberar a pausa: so o dono, na tela.
27. Depois, devolver o Portal no app em que estava. Ideia de ferramenta nova: skill `melhorar-portal`.

Nunca: root, fastboot, gravar sistema, atualizar pela Sony, adb direto para contornar a trava.

Resposta "esta versao do app ainda nao faz isso": o app do Portal e antigo; oferecer a atualizacao e esperar o sim. Quem tem o Chiaki Portal nao
instala o APK do Portal MCP: e o mesmo app, sem o jogo.

Dicas do MCP 1.0+:
- Resposta com "Nao repita": a acao foi enviada e so a leitura falhou. Conferir com `screenshot`, sem mandar de novo.
- Letra pequena na foto: `screenshot(regiao=[x1,y1,x2,y2])`. Para tocar, usar as coordenadas da foto inteira.
- Pasta cheia: `ver_pasta(pasta, buscar="nome")`.
