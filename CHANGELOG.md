# Mudancas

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
