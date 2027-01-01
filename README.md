<img src="painel/arte/icone-pequeno.png" width="96" alt="">

# Portal MCP

Let Claude operate a PlayStation Portal that **already runs Android (Q-HEN)**, and test the Portal's own controls with a small app.

[Português](README.pt-BR.md) · **[⬇ Download](https://github.com/juliosflores/portal-mcp/releases/latest)** · [Changelog](CHANGELOG.md) · [Ideas and bugs](https://github.com/juliosflores/portal-mcp/issues/new/choose)

It does not install Android, unlock anything or touch system partitions. Personal project, no warranty, not affiliated with Sony or with the author of Q-HEN.

## What you get

**The app, on the Portal.** Works without a PC and without AI.
- Controller test on a drawing of the Portal: 16 buttons, sticks, triggers, hold time.
- Stick circularity test, plus a **temporary** center and range calibration for replaced or drifting sticks. It never writes to the controller's permanent memory.
- Rumble, adaptive trigger and motion sensor test.
- Touchscreen dead-area test, and a sound test for headphone delay and left/right sides. New, not checked on a Portal yet.
- "Ready to play" check: controls, battery, heat, Wi-Fi band and channel, storage, screen timeout.
- Movie mode: dims the screen, opens Crunchyroll and puts your settings back afterwards, even after a restart. Real battery savings not measured yet.
- Optional alert at 80% charge, sleep timer for videos, brightness modes, Tailscale switch, 24-hour battery chart.
- No internet permission: the app itself sends nothing out.
- Languages: English, Portuguese, Spanish, French, German, Japanese, Korean, Chinese, Vietnamese and Russian. Most were translated by AI, so corrections are welcome: see [`painel/TRADUZIR.txt`](painel/TRADUZIR.txt).

**The MCP server, on your PC.** 36 tools for Claude Code over ADB, by cable or Wi-Fi.
- "Is my Portal ready to play?", "why does it stutter?", "open YouTube", "what resolution is this video?", "record the screen for 10 seconds", "send this file to the Portal".
- A 30-second network test counts stutters and points out a poor Wi-Fi band or channel.
- Tool replies are in Portuguese for now. Claude answers in your language.

## Install

**With Claude Code, on Windows**, paste this:

> Read https://github.com/juliosflores/portal-mcp/blob/main/INSTALL.md and install Portal MCP for me.

**Without Claude:** download the ZIP from the [latest release](https://github.com/juliosflores/portal-mcp/releases/latest), extract it to a permanent folder and double-click `Instalar.cmd`. A window with buttons gets what is missing, finds your Portal and installs the app.

**Just the app:** copy the APK from the same page to the Portal and open it there. Android 13 or newer. SHA-256 hashes are in the release.

You need Windows 10 or 11, Claude Code for the AI part, and a Portal already running Android with USB or Wi-Fi debugging on.

## Safety

- Only commands on a fixed list run ([`portal_mcp/guarda.py`](portal_mcp/guarda.py)). Root, fastboot, flashing and partition writes are not there.
- Android Settings and screens that look like reset or update are blocked for taps and keys.
- Installing, uninstalling, rebooting and turning on Wi-Fi debugging open a dialog on your PC. No answer in 60 seconds means no.
- The app has a pause button that stops this server from sending new requests.
- Your AI client may send screenshots and screen text to the model. Keep private things off the screen.

These checks lower the risk; they do not remove it. There is no public way to recover a bricked Portal.

## Tested, and not tested

Used on one Portal (Q-HEN, Android 15). Checked there: controller test, calibration, rumble and triggers, network test, screen recording, file transfer, Tailscale.
In that unit, average circularity error went from 15% to 6% (left) and from 9% to 5% (right) after calibration.
Not checked yet: whether a restart undoes the calibration, button input inside a real game, Bluetooth headphones, and the installer with a Portal that was never registered. The full list is in [`docs/PENDENCIAS.md`](docs/PENDENCIAS.md).

If you try it on another Portal, [tell me what happened](https://github.com/juliosflores/portal-mcp/issues/new/choose), good or bad.

## Credits

Based on [android-mcp-server](https://github.com/minhalvp/android-mcp-server) (Apache-2.0); changes are in [`NOTICE`](NOTICE). Calibration commands come from [dualshock-tools](https://github.com/dualshock-tools/dualshock-tools.github.io) (MIT).
