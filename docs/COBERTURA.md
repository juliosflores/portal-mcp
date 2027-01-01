# O que o MCP cobre do app

Atualizar quando nascer uma tela no app ou uma ferramenta. "Precisa do app" está detalhado em `PENDENCIAS.md`.

## Telas e ações do app

| No app | No MCP |
|---|---|
| Início e aba Jogar: checagem antes de jogar | `pronto_para_jogar` |
| Bateria, temperatura, espaço, Wi-Fi, canal, USB Hub, desempenho | `estado` |
| Modos Jogar e Economizar | `brilho` + `tempo_de_tela` (100% e 30 min; 30% e 1 min) |
| Modo filme | `modo_filme` |
| Brilho, volume, tempo de tela | `brilho`, `volume`, `tempo_de_tela` (sem valor, `brilho` e `tempo_de_tela` só leem) |
| Tailscale | `tailscale`, `estado` |
| Bluetooth | `bluetooth` (só lê) |
| Atalhos dos apps | `apps`, `abrir_app` |
| Jogar, Consoles e Ajustes do jogo | `jogar` (só na versão do app com o jogo dentro) |
| Depuração | `ligar_depuracao_wifi` (com o sim do dono) |
| Jogar fora de casa | `pronto_para_jogar(fora_de_casa=true)`, `ps5_na_rede` |
| Bateria e cabo | `testar_cabo` (quedas, tensão, calor; sem watts ao vivo) |
| Teste do controle | `treino` abre; apertar é com o dono |
| Vibração e gatilhos, Som, Toque | `tela_de_teste` abre (e também as abas Início, Jogar e Controle); tocar e sentir é com o dono |
| Calibrar | só o dono, de propósito fora do alcance do PC |
| Copiar relatório | `diagnostico(relatorio=true)` |
| Hora de dormir | `hora_de_dormir`; `midia("pausar")` pausa agora |
| Gráfico de 24 h, gasto em espera | `historico_bateria` |
| Alerta de 80%, idioma, segurar apps ao acordar | `ajuste_app` |
| Histórico de pedidos e pausa do acesso | só o dono; a pausa vale para o MCP |

## Comandos do `Canal`

| Comando | Quem usa no MCP |
|---|---|
| `ler`, `tela`, `apps`, `arquivo`, `sistema` | a trava consulta sozinha antes de cada pedido (`Portal._consultar_painel`) |
| `teste` | `diagnostico` (versão do app) |
| `texto` | `type` com acentos |
| `ajuste` | `modo_filme`, `hora_de_dormir`, `historico_bateria`, `ajuste_app`, `tela_de_teste`: pedidos fixos |
| `jogo` | `jogar`: três telas fixas, só na versão com o jogo dentro |
