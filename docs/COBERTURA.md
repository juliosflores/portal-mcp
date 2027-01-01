# O que o MCP cobre do app

Atualizar quando nascer uma tela no app ou uma ferramenta. "Precisa do app" está detalhado em `PENDENCIAS.md`.

## Telas e ações do app

| No app | No MCP |
|---|---|
| Início e aba Jogar: checagem antes de jogar | `pronto_para_jogar` |
| Bateria, temperatura, espaço, Wi-Fi, canal, USB Hub, desempenho | `estado` |
| Modos Jogar e Economizar | `brilho` + `tempo_de_tela` (100% e 30 min; 30% e 1 min) |
| Modo filme | `brilho` + `tempo_de_tela`; devolver os ajustes sozinho precisa do app |
| Brilho, volume, tempo de tela | `brilho`, `volume`, `tempo_de_tela` (sem valor, `brilho` e `tempo_de_tela` só leem) |
| Tailscale | `tailscale`, `estado` |
| Bluetooth | `bluetooth` (só lê) |
| Atalhos dos apps | `apps`, `abrir_app` |
| Depuração | `ligar_depuracao_wifi` (com o sim do dono) |
| Jogar fora de casa | `pronto_para_jogar(fora_de_casa=true)`, `ps5_na_rede` |
| Bateria e cabo | `testar_cabo` (quedas, tensão, calor; sem watts ao vivo) |
| Teste do controle | `treino` abre; apertar é com o dono |
| Vibração e gatilhos, Som, Toque | só o dono, na tela (o PC não abre) |
| Calibrar | só o dono, de propósito fora do alcance do PC |
| Copiar relatório | `diagnostico(relatorio=true)` |
| Hora de dormir | `midia("pausar")` pausa agora; marcar horário precisa do app |
| Gráfico de 24 h, gasto em espera, alerta de 80% | precisa do app |
| Histórico de pedidos e pausa do acesso | só o dono; a pausa vale para o MCP |
| Idioma, segurar apps ao acordar | só o dono |

## Comandos do `Canal`

| Comando | Quem usa no MCP |
|---|---|
| `ler`, `tela`, `apps`, `arquivo`, `sistema` | a trava consulta sozinha antes de cada pedido (`Portal._consultar_painel`) |
| `teste` | `diagnostico` (versão do app) |
| `texto` | `type` com acentos |
