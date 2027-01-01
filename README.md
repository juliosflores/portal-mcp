<img src="docs/imagens/banner.jpg" width="100%" alt="Drawing of a PlayStation Portal with the Portal MCP home screen: Ready to play, battery at 82%, Play, Movie and Save power modes, Wi-Fi, Tailscale, Sleep timer and Bluetooth.">

# Portal MCP

An app that tests and tunes a PlayStation Portal **already running Android (Q-HEN)**. An optional PC server also lets Claude operate the Portal for you.

[![Downloads](https://img.shields.io/github/downloads/juliosflores/portal-mcp/total?label=downloads&color=0070d1)](https://github.com/juliosflores/portal-mcp/releases)

**[⬇ Download](https://github.com/juliosflores/portal-mcp/releases/latest)** · [Português](README.pt-BR.md) · [Changelog](CHANGELOG.md) · [Ideas and bugs](https://github.com/juliosflores/portal-mcp/issues/new/choose)

> **Want to help test?** [1.1.0 beta 1](https://github.com/juliosflores/portal-mcp/releases/tag/v1.1.0-beta1) is out. The download above stays on 1.0.0, the stable version. This page describes both: what is new in the beta is marked **(1.1 beta)**.

It does not install Android, unlock anything or touch system partitions. Personal project, no warranty. Not affiliated with Sony or with the author of Q-HEN.

<sub>The pictures on this page are drawings made from the app's own art and text, with sample numbers. They are not photos or screenshots.</sub>

## Install in 3 steps

1. **Download** the ZIP from the [latest release](https://github.com/juliosflores/portal-mcp/releases/latest) and extract it to a folder that will stay put.
2. **Double-click `Instalar.cmd`.** A window with buttons opens. If Google's ADB tool is missing, it asks before downloading it.
3. **Plug in the Portal** and follow the window. It finds the Portal, asks for your OK and installs the app.

When you finish, tap "USB Hub" until it says "DualSense". The Portal's controls stop while it says "USB-C".

**What you need first**

- A PlayStation Portal that already runs Android with Q-HEN.
- USB debugging turned on in the Portal, and a USB-C cable that carries data.
- Windows 10 or 11.
- Claude Code, only if you want the AI part. Tick that box in the installer.

**Other ways**

- **Just the app, no PC:** copy the APK from the release to the Portal and open it there. Android 13 or newer. SHA-256 hashes are in the release.
- **Let Claude install it:** open Claude Code on Windows and paste this.

> Read https://github.com/juliosflores/portal-mcp/blob/main/INSTALL.md and install Portal MCP for me.

If Windows blocks `Instalar.cmd`, leave the protection on and use the APK. The full guide is in [INSTALL.md](INSTALL.md).

## What the app does

It works without a PC and without AI. It has no internet permission, so the app itself sends nothing out.

### Play

<img src="docs/imagens/play.jpg" width="100%" alt="Drawing of the Play tab: a checklist with controls, battery, temperature, Wi-Fi, storage and screen time, next to brightness, volume and the test shortcuts.">

- One checklist before a game: controls, battery and time left, heat, Wi-Fi, free storage and screen timeout. Most items open the place where you fix them.
- **Play button (1.1 beta):** large, on the Home tab. It opens the Remote Play app you have installed.
- **At home (1.1 beta):** pauses Tailscale and opens Remote Play straight over Wi-Fi.
- Play and Save power modes set brightness and screen timeout in one tap. In the 1.1 beta, the Play mode is called Game mode.
- Shortcuts to your installed apps on the Home tab.
- **Play away from home:** six steps that show where you got stuck. The app checks internet, the Remote Play app and Tailscale. You tick what is done on the PS5 and at home. In the 1.1 beta it also asks what stays on at home (Android TV, old phone, Apple TV, PC, or only a jailbroken PS5) and shows the steps for it.

### Movie

<img src="docs/imagens/movie.jpg" width="100%" alt="Drawing of the Movie mode window: brightness at 50%, Android Battery Saver, Bluetooth, Tailscale, and the Cancel and Turn on buttons.">

- Sets the brightness you pick, starting at 50%, and keeps the screen on for up to 60 minutes without a touch.
- Turn it off and your old brightness and timeout come back. It is built to restore them after a restart too.
- Offers Android Battery Saver, turning Bluetooth off and pausing Tailscale. You decide each one.
- How much battery it saves has **not been measured yet**.

### Controls

<img src="docs/imagens/controls.jpg" width="100%" alt="Drawing of the controller test: the cross button lit, R2 at 64%, the left stick tilted, and the circle drawn by each stick.">

- **Buttons and sticks:** press something and it lights up on a drawing of the Portal. It counts 16 buttons and shows how long you held them.
- **Other buttons:** shows the name and number Android gives them, including PS.
- **Stick circle:** rotate each stick to see its average error, its shortest side and how far it rests from center.
- **Wear over time:** keeps one result per day. After a week, it shows how the sticks used to be.
- **Rumble:** light and strong.
- **Adaptive triggers:** stiff, gun and pulsing. The effect is turned off at the end.
- **Motion:** a level that follows the Portal as you tilt it.
- **Temporary calibration:** sets the center and range of replaced or drifting sticks. It never writes to the controller's permanent memory. A restart should undo it, but that is not confirmed yet.
- **Keyboard:** a text field to test typing.

### Screen and sound

- Brightness, volume and time until the screen turns off. On the tested Portal, Android ignored volume changes, so use the physical buttons.
- Touch test: paint the whole grid with your finger. Squares that stay dark did not feel it.
- Sound test: match a click with a flash to read the headphone delay in milliseconds. It also plays the left and right sides alone.

### Battery and cable

- Watts going in or out right now, the average, and a live chart.
- Counts how many times the charger dropped while you move the cable.
- 24-hour battery chart, and how much it loses per hour with the screen off.
- Optional alert at 80%. It only warns you. Cutting the charge would need root.

### Wi-Fi

- Signal, band and channel.
- Warns about weak signal and 2.4 GHz. If the channel is shared with radar, it suggests others to try when games stutter.

### Bluetooth

- Shows whether headphones are connected, and their name. One tap opens the Bluetooth settings.

### More

- **Sleep timer:** pauses the video or music after 30, 60 or 90 minutes.
- **Hold back apps on wake:** optional and off by default. It is meant to stop game apps that launch every time the Portal wakes up.
- **10 languages:** a button at the top switches between English, Portuguese, Spanish, French, German, Japanese, Korean, Chinese, Vietnamese and Russian, or follows the Portal.
- **Report:** copies model, Android version, battery, Wi-Fi signal and controller details to paste when you ask for help. No serial number, account, network name or address.
- **Tailscale:** turns the VPN you already have on or off.
- **PC access:** see the latest requests, pause them, or allow them for one hour.

## What the MCP server does

It runs on your PC and gives Claude Code **50 tools** for the Portal, by cable, Wi-Fi or Tailscale. You just talk:

| You say | What happens |
|---|---|
| "Is my Portal ready to play?" | Checks controls, battery, heat, Wi-Fi, storage and network. Says if the likely problem is the network or the Portal |
| "The image stutters sometimes" | Measures the network for 30 seconds, counts the stutters and suggests a better band or channel |
| "Why did that app close?" | Lists the last times it closed and why: memory, freeze, error or closed by you |
| "Can I play away from home?" | Checks the Remote Play app and Tailscale, then lists what only you can check on the PS5 and at home |
| "Is the charger or cable bad?" | Watches the charge for up to 60 seconds and counts how many times it dropped while you move the cable |
| "What is filling my storage?" | Lists how much each subfolder takes, largest first |
| "Make a test report" | Writes a report with no personal data, ready to paste in a GitHub issue |
| "Is my PS5 on?" | Asks on your home network and says on, resting or no answer. It does not wake the PS5 |
| "Open this YouTube link on the Portal" | Opens that video. Also works with Crunchyroll and Netflix titles |
| "Open YouTube" | Opens the app and checks that it is on screen |
| "Pause the video" | Sends pause or skip without reading the screen |
| "What resolution is this video?" | Measures the video layer on screen |
| "Send this folder to the Portal" | Checks the free space, copies it and never overwrites a file |
| "Back up my PPSSPP saves" | Copies the save folder to the PC with date and time |
| "Record the screen for 10 seconds" | Saves an MP4 on the PC, without sound |
| "Set the brightness to 40%" | Changes it and checks the result |
| "Turn on Movie mode" **(1.1 beta)** | Lowers the brightness and puts your settings back when you turn it off |
| "Pause this in half an hour" **(1.1 beta)** | Sets the sleep timer in the app |
| "How much battery did it lose today?" **(1.1 beta)** | Reads the last 24 hours from the app |
| "Give me the controls back" | Switches USB Hub to DualSense |

<details>
<summary><b>All 50 tools</b></summary>

| Area | Tools |
|---|---|
| Status | `estado`, `diagnostico`, `pronto_para_jogar`, `bluetooth` |
| Problems | `testar_rede`, `testar_cabo`, `ps5_na_rede`, `erros_recentes`, `por_que_fechou` |
| Video | `video`, `quadros`, `midia` |
| Screen | `snapshot`, `screenshot`, `gravar_tela`, `tap`, `swipe`, `arrastar`, `type`, `key` |
| Games | `controle`, `analogico`, `sequencia`, `treino` |
| Settings | `brilho`, `volume`, `tempo_de_tela`, `tailscale`, `modo_filme`, `hora_de_dormir`, `historico_bateria`, `ajuste_app`, `tela_de_teste` |
| Apps | `apps`, `jogar`, `abrir_app`, `abrir_link`, `fechar_app`, `instalar_apk`*, `desinstalar_app`* |
| Files | `ver_pasta`, `criar_pasta`, `mover_arquivo`, `enviar_arquivo`, `buscar_arquivo` |
| Q-HEN | `usb_hub`, `desempenho` |
| Connection | `reconectar`, `ligar_depuracao_wifi`*, `reiniciar`* |

\* Opens a dialog on your PC and waits for you.

**Only in the 1.1 beta:** `testar_cabo`, `modo_filme`, `hora_de_dormir`, `historico_bateria`, `ajuste_app`, `tela_de_teste` and `jogar`. All but `testar_cabo` also need the 1.1 app on the Portal. `jogar` only works with [Chiaki Portal](https://github.com/juliosflores/chiaki-portal), the version of this app with PS5 Remote Play inside.

</details>

Tool names and replies are in Portuguese for now. Claude answers in your language.

**Without Claude:** `Monitor.cmd` opens a small window on Windows with status, temperature, a network check and recent errors.

<details>
<summary><b>Register the server by hand</b></summary>

The installer does this for you. If Claude refused it, open PowerShell in the project folder and run:

```powershell
claude mcp add -s user portal -- "$PWD/.venv/Scripts/python.exe" "$PWD/iniciar.py"
```

Then start a new Claude Code session.

</details>

## Related: Chiaki Portal

[Chiaki Portal](https://github.com/juliosflores/chiaki-portal) is this app with PS5 Remote Play inside. It is a separate project because its code has another license (AGPL) and needs internet. Both use the same app name on Android, so you keep only one of them: if you have Chiaki Portal, do not install this APK.

## Extra: swapping ✕ and ○

A [short guide](docs/botoes.md) for the apps that let you swap them.

## Extra: Turnip driver for emulators

A graphics driver made for the Portal's GPU. It can help emulators that accept a custom driver, such as PPSSPP.

**[Download and steps](extras/turnip/README.md)**

It was built and published by **TheFloW**, author of Q-HEN, in [TheOfficialFloW/mesa](https://github.com/TheOfficialFloW/mesa). This is an unmodified copy. We have **not tested it in a game**, and results vary. It does not change streaming, other apps or the system.

## Safety

There is no public way to recover a bricked Portal. So the server has hard limits:

| It never | Why |
|---|---|
| Roots, flashes, uses fastboot or writes to partitions | One mistake there can kill the Portal |
| Runs free commands | Only a [fixed list](portal_mcp/guarda.py) passes. Anything new is refused |
| Taps inside Android Settings | A wrong tap there could change or erase something important |
| Disables system packages | At least two owners got [stuck at the logo](INSTALL.md#a-package-you-should-never-disable) that way |
| Installs, uninstalls, restarts or turns on Wi-Fi debugging by itself | A dialog opens on your PC. No answer in 60 seconds means no |
| Saves the stick calibration in the controller | A bad value would be permanent |

In other apps, it also refuses to tap on screens that look like a reset or an update.

You can pause the PC's access from the app at any time. An action already running will still finish.

Your AI client may send screenshots and screen text to the model. Keep private things off the screen.

These checks lower the risk. They do not remove it.

## Tested, and not tested

Everything was tried on **one** Portal, with Q-HEN and Android 15.

**Checked on the Portal**

- The app's home screen and the controller test. 12 of the 16 buttons responded. Create, Options, L3 and R3 still need a check.
- Stick calibration. Average circle error went from 15% to 6% on the left and from 9% to 5% on the right.
- The three trigger effects, the keyboard test, the touch test and turning on Movie mode.
- The language button (Portuguese to English and back) and the battery screen without the charger.
- Opening a YouTube link, pausing and resuming it, dragging on the screen, and finding a PS5 that was on.
- The server by cable and Wi-Fi: status, ready-to-play check, why an app closed, taps, typing, sending files and whole folders, dated backups, installing apps, USB Hub, Tailscale, brightness and screen timeout.

**Not checked yet**

- **1.1.0 beta 1:** the published app was built and passed the automatic tests, but that exact file was not installed on a Portal. The new Home screen with the large Play button was seen there in Chiaki Portal, which uses the same screens. The At home button, the new Play away from home steps and the new tools that control the app still need a check.
- Whether a restart undoes the calibration, or restores your settings if Movie mode was on.
- Battery savings in Movie mode.
- The redesigned screens of 1.0.0 as a whole. Some text may be cut off.
- The other languages on screen, the battery screen while charging, 80% alert, stick history and the option that stops apps on wake.
- Anything with Bluetooth headphones, including the sound test.
- Button presses sent by Claude inside a real game, and restarting through Claude.
- Skipping (`midia`), links to Crunchyroll and Netflix (`abrir_link`), and a PS5 in rest mode (`ps5_na_rede`).
- The "Play away from home" steps, on the screen and away from home.
- The Turnip driver in a game.
- The installer with a Portal that was never registered, and on a PC that never had Python.

The full lists are in [docs/PENDENCIAS.md](docs/PENDENCIAS.md) and [docs/PEDIDOS.md](docs/PEDIDOS.md), in Portuguese.

## Ideas and problems

Tried it on another Portal? [Tell me what happened](https://github.com/juliosflores/portal-mcp/issues/new/choose), good or bad. There is one form for ideas and one for problems. Any language is fine.

**Help test it:** with Claude Code, ask for "a Portal MCP test report" (`diagnostico(relatorio=true)`). It only reads, and is built to leave out serial number, IP address, Wi-Fi name, accounts and file names. Read it, then paste it in an issue.

**Change it:** [CONTRIBUTING.md](CONTRIBUTING.md) has the setup, how to test without a Portal and how to add a tool.

For a problem, open Activity in the app, tap **Copy report** and paste it. Do not post serial numbers, IP addresses or pictures that show accounts.

To fix a translation, see [painel/TRADUZIR.txt](painel/TRADUZIR.txt).

## Made with help from AI

Much of the code, the translations and this page were made with help from Claude, an AI. The owner decides what goes in and tries it on a real Portal. The app's wave background was made with ChatGPT. Mistakes are possible, so reports help.

## Credits and license

- The server is based on [android-mcp-server](https://github.com/minhalvp/android-mcp-server) (Apache-2.0).
- The calibration commands come from [dualshock-tools](https://github.com/dualshock-tools/dualshock-tools.github.io) (MIT).
- The Turnip driver is by TheFloW, based on Mesa ([license](extras/turnip/LICENSE-Mesa-MIT.txt)).

This project uses the [Apache-2.0 license](LICENSE). Changes and notices are in [NOTICE](NOTICE).
