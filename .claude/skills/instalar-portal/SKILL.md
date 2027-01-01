---
name: instalar-portal
description: Instalar ou atualizar o Portal MCP no Windows e no PlayStation Portal com o Instalar.cmd. Use quando o dono disser "instala o Portal MCP", "instala em outro PC", "atualiza o app do Portal", "o instalador deu falta", "o Claude nao acha o portal".
---

Siga o `INSTALAR.md` da raiz. E a fonte unica: passo novo entra la, nao aqui.

Resumo: `.\Instalar.cmd --so-windows --sim` cuida do PC; `.\Instalar.cmd --so-portal --sim` cadastra e instala o app. O `--sim` nao
responde a janela do Windows: so o dono. Sem opcao nenhuma (dois cliques) abre a janela `janela_instalar.py`, para pessoas.

Ao publicar um APK novo: trocar `APK_NOME`, `APK_URL` e `APK_SHA256` em `instalar.py` juntos, depois testar numa pasta limpa
(o mesmo vale para o `uv` no `Instalar.cmd` e o ADB em `instalar.py`: versao, endereco e hash juntos)
com `CLAUDE_CONFIG_DIR` apontando para uma pasta temporaria, para nao mexer no Claude de verdade.
