---
name: usar-portal
description: Operar o PlayStation Portal do dono pelo MCP "portal" - ver a tela, abrir app, medir a qualidade do video, mandar arquivo, instalar APK, voltar os controles. Use quando o dono disser "mexe no Portal", "abre X no Portal", "o video esta em quantos p?", "o Portal nao aparece", "os controles do Portal pararam", "instala esse APK no Portal".
---

1. `estado`. Nao apareceu: pedir cabo + "USB Hub" ate "USB-C", ou "Depuracao por Wi-Fi" ligada.
2. Se ha video tocando ou app aberto, avisar o dono antes de tomar a tela.
3. `snapshot` para ler a tela e tocar por `ref`; `screenshot` so quando o texto nao basta.
4. Qualidade do video: `video` com `segundos: 25`, porque o streaming comeca baixo e sobe.
5. Controles ou luz parados = USB Hub em USB-C. Com Wi-Fi: `reconectar(via="wifi")`, depois `usb_hub("DualSense")`.
6. Instalar, desinstalar, reiniciar, ligar depuracao: mostrar o que vai acontecer, esperar o sim dele, so entao usar o codigo.
7. Devolver o Portal no app em que estava.

Nunca: root, fastboot, gravar sistema, atualizar pela Sony, adb direto para contornar a trava.
