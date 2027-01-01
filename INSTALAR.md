# Instalar

[English](INSTALL.md)

## Com dois cliques
1. Baixe o projeto e **extraia o ZIP inteiro** em Documentos. Abrir o arquivo de dentro do ZIP não funciona.
2. Dê dois cliques em `Instalar.cmd`. Na primeira vez ele baixa o que falta e demora um pouco.
3. Siga a janela. Ela acha o Portal no cabo sozinha e, se algo faltar, diz o que fazer.
4. O Windows pergunta se pode instalar o app: clique em **Sim** em até 60 segundos.

O Claude é opcional. Pode rodar de novo quando quiser: o que já está pronto é mantido.
Se o Windows bloquear o arquivo, não desligue a proteção: copie o APK para o Portal e abra por lá.

## Com o Claude
Abra o Claude Code no Windows e cole isto.

> Leia https://github.com/juliosflores/portal-mcp/blob/main/INSTALAR.md e instale o Portal MCP para mim.

## O que precisa antes
- Windows 10 ou 11. O Claude Code só é preciso para usar com o Claude.
- Um PlayStation Portal que **já tenha** Android com Q-HEN. Este projeto não instala nenhum dos dois.
- Um cabo USB-C, com a depuração USB ligada no Portal.

## Passos para o Claude
1. Conte ao dono o que será instalado e espere o sim: esta pasta, o `uv` (16 MB, GitHub da Astral) e o ADB (8 MB, site do Google,
   [termos](https://developer.android.com/studio/terms)) se faltarem, conferidos por SHA-256 e guardados em `ferramentas/`, o registro `portal` no Claude Code, a skill `usar-portal` e o app Portal MCP (cerca de 1 MB) no Portal.
2. Pergunte em que pasta permanente deixar. Se ela já tiver o projeto, atualize sem apagar `serie.txt`, `tailscale.txt` nem
   `painel/saida`. Para baixar:
   `git clone https://github.com/juliosflores/portal-mcp`, ou o
   [ZIP](https://github.com/juliosflores/portal-mcp/archive/refs/heads/main.zip).
3. Não abra o `Instalar.cmd` sem opções: ele mostra a janela, que é para pessoas. Use os comandos abaixo.
4. Na pasta do projeto, a parte do PC:
   ```powershell
   .\Instalar.cmd --so-windows --sim
   ```
5. Peça ao dono: cabo no PC, botão "USB Hub" do Q-HEN em "USB-C" e permitir a depuração na tela do Portal. Depois:
   ```powershell
   .\Instalar.cmd --so-portal --sim
   ```
   Abre uma janela do Windows por 60 segundos. **Só o dono responde.** Avise antes de rodar.
6. Cada linha sai com `[ok]` ou `[falta]`. Resolva o que faltou e rode de novo: o que já está pronto é mantido.
7. Peça uma conversa nova no Claude e teste com "mostra o estado do meu Portal".
8. No fim, o "USB Hub" volta para "DualSense". Em "USB-C" os controles do Portal ficam parados.

## Mandar um relatório de teste
Depois de instalar, peça ao Claude "um relatório de teste do Portal MCP". Ele roda `diagnostico(relatorio=true)`: só lê, sai em inglês e é montado para não levar dado pessoal. Leia e cole numa [issue do GitHub](https://github.com/juliosflores/portal-mcp/issues/new/choose). O Claude não publica sem o seu sim. Para mexer no código, veja o [CONTRIBUTING.md](CONTRIBUTING.md#em-português).

## Calibrar os analógicos
Para quem trocou a peça ou vê o giro torto. Precisa do app 0.7.0 ou mais novo.
Num Portal com analógicos trocados, a sobra com ele solto caiu de 5 a 7% para 1% (esquerdo) e de 4 a 5% para 2% (direito).
O erro médio do giro caiu de 15% para 6% (esquerdo) e de 9% para 5% (direito).

1. "USB Hub" em "DualSense". No app Portal MCP, abra o teste do controle, gire os dois analógicos e anote o erro de cada um.
2. Toque em **Calibrar**, depois em **Começar**, e permita o uso do controle.
3. Solte os dois analógicos enquanto ele mede o centro.
4. Gire os dois encostando na borda, 4 voltas cada, e toque em **Terminei**.
5. Gire de novo no teste e compare com o que anotou. Zero não é o alvo: pelo projeto dualshock-tools, o controle sai de
   fábrica com quase 10% de erro, e de 7 a 9% é o recomendado. Lado que não chega perto da borda pode ser encaixe ou peça.

A calibração é provisória: reiniciar o Portal deve desfazer. O app não tem comando para gravar de forma permanente.
Só o dono faz isto, com o dedo: o Claude explica e compara os números, mas a trava não deixa o PC tocar nessa tela.

## O que o Claude não faz
- Não clica na janela de confirmação nem instala por `adb install` para fugir dela.
- Não usa root, fastboot, flash ou partições, e não desbloqueia nada. O Portal não tem recuperação pública.
- Não publica `serie.txt` nem `tailscale.txt`.
- Não troca um servidor `portal` que já exista em outra pasta sem o dono pedir.

## Pacote que nunca se desativa
No sistema original da Sony, ao menos dois donos ficaram presos no logo depois de desativar `com.playstation.qlite.qmaster`
([relato 1](https://github.com/milh0usec/psportal-6.0.0-root/issues/6), [relato 2](https://github.com/Axixi2233/psportal-console/issues/3)).
Este projeto recusa desativar qualquer pacote, de propósito. Não há recuperação pública.

## Para tirar
`claude mcp remove portal -s user`, apagar a skill `usar-portal` da pasta `.claude/skills` do usuário, desinstalar o app
Portal MCP no próprio Portal e apagar a pasta do projeto.
