# Install

[Português](INSTALAR.md)

## With a double-click
1. Download the project and **extract the whole ZIP** into Documents. Opening the file from inside the ZIP does not work.
2. Double-click `Instalar.cmd`. The first time it downloads what is missing and takes a while.
3. Follow the window. It finds the Portal on the cable by itself and, if something is missing, says what to do.
4. Windows asks if it may install the app: click **Yes** within 60 seconds.

Claude is optional. You can run it again at any time: finished steps are kept.
If Windows blocks the file, do not turn off the protection: copy the APK to the Portal and open it there.

## With Claude
Open Claude Code on Windows and paste this.

> Read https://github.com/juliosflores/portal-mcp/blob/main/INSTALL.md and install Portal MCP for me.

## Before you start
- Windows 10 or 11. Claude Code is only needed to use it with Claude.
- A PlayStation Portal that **already runs** Android with Q-HEN. This project installs neither.
- A USB-C cable, with USB debugging turned on in the Portal.

## Steps for Claude
1. Tell the owner what will be installed and wait for a yes: this folder, `uv` (16 MB, Astral's GitHub) and ADB (8 MB, from Google,
   [terms](https://developer.android.com/studio/terms)) if missing, checked by SHA-256 and kept in `ferramentas/`, the `portal` entry in Claude Code, the `usar-portal` skill, and the Portal MCP app (about 1 MB).
2. Ask for a permanent folder. If the project is already there, update it without deleting `serie.txt`, `tailscale.txt` or
   `painel/saida`. To download: `git clone https://github.com/juliosflores/portal-mcp`, or the ZIP from the latest release.
3. Do not run `Instalar.cmd` without options: that opens the window, which is for people. Use the commands below.
4. In the project folder, set up the PC:
   ```powershell
   .\Instalar.cmd --so-windows --sim
   ```
5. Ask the owner to plug in the cable, tap the Q-HEN "USB Hub" button until it says "USB-C", and allow debugging on the Portal. Then:
   ```powershell
   .\Instalar.cmd --so-portal --sim
   ```
   A Windows dialog opens for 60 seconds. **Only the owner answers it.** Say so before running.
6. Each line starts with `[ok]` or `[missing]` (`[falta]` on a Windows in Portuguese). Fix what is missing and run again; finished steps are kept.
7. Ask for a new Claude conversation and test with "show me the state of my Portal".
8. At the end, set "USB Hub" back to "DualSense". The Portal's controls do not work in "USB-C".

## Sending a test report
After installing, ask Claude for "a Portal MCP test report". It runs `diagnostico(relatorio=true)`: read-only, in English, built to carry no personal data. Read it, then paste it in a [GitHub issue](https://github.com/juliosflores/portal-mcp/issues/new/choose). Claude should not post it without your yes. To change the code, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Calibrating the sticks
For replaced sticks or an uneven circle. Only the owner does this, by touch; the PC cannot reach that screen.
1. "USB Hub" on "DualSense". In the app, open Controls, rotate both sticks and read the error of each one.
2. Tap **Calibrate**, then **Start**, and allow access to the controller.
3. Let go of both sticks while it measures the center.
4. Rotate both along the edge, 4 turns each, then tap **Done**.
5. Rotate again and compare. Zero is not the goal: up to 10% is normal.

It is temporary. A restart should undo it, but that has not been confirmed yet.

## What Claude must not do
- Click the confirmation dialog, or use `adb install` to get around it.
- Use root, fastboot, flash or partitions, or unlock anything.
- Publish `serie.txt` or `tailscale.txt`.
- Replace a `portal` server registered from another folder unless the owner asks.

## A package you should never disable
On Sony's original system, at least two owners got stuck at the logo after disabling `com.playstation.qlite.qmaster`
([report 1](https://github.com/milh0usec/psportal-6.0.0-root/issues/6), [report 2](https://github.com/Axixi2233/psportal-console/issues/3)).
This project refuses to disable any package, on purpose. There is no public recovery.

## Removing it
`claude mcp remove portal -s user`, delete the `usar-portal` skill from `.claude/skills` in the user folder, uninstall the app on the Portal and delete the project folder.
