# Post para o GBAtemp

Secao: Sony PlayStation 5 (https://gbatemp.net/forums/sony-playstation-5.298/). Ler as regras do site antes de postar.
Anexar 2 ou 3 fotos do app, sem conta, nome de Wi-Fi ou endereco na tela.

## Title

[Release] Portal MCP v1.0.0 - controller tests and temporary stick calibration for the PlayStation Portal (Q-HEN)

## Text

Hi all. I have a PlayStation Portal running Q-HEN (Android 15). I replaced the sticks on mine, the circles came out uneven, and I wanted a way to check and fix that on the Portal itself. That became a small app, plus an optional PC part that lets Claude operate the Portal over ADB.

Up front: most of the code was written with AI, and I am not a programmer. I test it on my own Portal. Source is open: https://github.com/juliosflores/portal-mcp

**The app (no PC or AI needed)**
- Tests all 16 buttons, sticks and triggers on a drawing of the Portal
- Measures stick circularity and does a temporary center and range calibration. It does not write to the controller's permanent memory
- Tests rumble, adaptive triggers and motion
- Finds touchscreen dead areas, and helps you measure headphone delay by eye and ear
- Shows Wi-Fi band and channel, battery, heat and storage before you play
- Movie mode (dims the screen, opens Crunchyroll, then restores your settings), sleep timer, battery chart, optional 80% charge alert
- No internet permission

On mine, average circularity error went from 15% to 6% on the left stick and from 9% to 5% on the right.

**The PC part (optional, Windows, needs Claude Code)**
- Lets Claude read the screen, open apps, move files, record the screen and measure network stutter
- Only runs commands from a fixed list: no root, no fastboot, no flashing
- Installing, uninstalling or rebooting opens a dialog on the PC that you have to accept

**What it does not do**
It does not install Android or unlock anything. You need Q-HEN already running. All credit for that goes to TheFloW. The calibration commands come from the dualshock-tools project.

**Not tested yet**
- Any Portal other than mine
- Whether a restart clears the calibration. It should
- Bluetooth headphones
- How much battery movie mode really saves
- The translations. The app has 10 languages, mostly translated by AI, so corrections help a lot

Download: https://github.com/juliosflores/portal-mcp/releases/latest

What would you want it to do? Ideas and bug reports are welcome here or on GitHub: https://github.com/juliosflores/portal-mcp/issues/new/choose
If you report a problem, the "Copy report" button in the app gives you the details without personal data.
