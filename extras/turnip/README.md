# Turnip driver for emulators

[Português abaixo](#em-português)

`turnip-adreno610-bengal-27.0.0-devel.zip` is the Mesa Turnip Vulkan driver built for the PlayStation Portal's GPU (Adreno 610).
It can help emulators that accept a custom driver, such as PPSSPP. It does not change streaming, other apps or the system.

- Built and published by TheFloW, author of Q-HEN: [TheOfficialFloW/mesa](https://github.com/TheOfficialFloW/mesa/releases/tag/bengal-latest).
  This is an unmodified copy of the 29 December 2026 build. Check there for a newer one.
- We have not tested it in a game yet. Results vary by game.
- Mesa is mostly MIT licensed: see `LICENSE-Mesa-MIT.txt` and the source repository above.
- SHA-256: `f77c4e57e1e7b7ad791e3ec9ae4b05d82b618c913d9de208fd25c17083bdcfc3`

## Use it in PPSSPP

1. Copy the zip to the Portal's Download folder. Do not unzip it. With the MCP, just ask Claude to send it.
2. In PPSSPP, set the graphics backend to Vulkan.
3. Open Settings, Tools, Developer tools, Custom driver manager. Install the zip and select it.
4. Restart PPSSPP. If a game gets worse or does not open, go back to the same screen and choose the default GPU driver.

## Em português

`turnip-adreno610-bengal-27.0.0-devel.zip` é o driver de vídeo Mesa Turnip feito para a GPU do PlayStation Portal (Adreno 610).
Pode ajudar emuladores que aceitam driver próprio, como o PPSSPP. Não muda streaming, outros apps nem o sistema.

- Feito e publicado por TheFloW, autor do Q-HEN, no link acima. Esta é uma cópia sem alteração da versão de 29/12/2026.
- Ainda não testamos num jogo. O resultado varia de jogo para jogo.

1. Copie o zip para a pasta Download do Portal, sem abrir. Com o MCP, é só pedir para o Claude mandar.
2. No PPSSPP, escolha Vulkan nos gráficos.
3. Abra Configurações, Ferramentas, Ferramentas do desenvolvedor, Gerenciador personalizado do driver. Instale o zip e escolha ele.
4. Feche e abra o PPSSPP. Se piorar, volte nessa tela e escolha o driver padrão da GPU.
