"""A trava: o que pode e, principalmente, o que nunca pode."""

import pytest

from portal_mcp import guarda

PROIBIDOS = [
    ("root",), ("unroot",), ("remount",), ("disable-verity",), ("sideload", "x.zip"), ("kill-server",), ("tcpip", "5555"),
    ("reboot", "bootloader"), ("reboot", "fastboot"), ("reboot", "recovery"), ("reboot", "sideload"),
    ("install", "-r", "-d", "a.apk"), ("install", "-r", "a.zip"), ("uninstall", "-k", "com.app.x"), ("uninstall", "com.a.b; reboot"),
    ("push", "C:/a", "/system/bin/a"), ("push", "C:/a", "/sdcard/../system/a"), ("push", "C:/a", "/dev/block/by-name/boot_a"),
    ("push", "C:/a", "/data/local/tmp/a"), ("push", "--sync", "/sdcard/a"), ("pull", "/data/data/x", "C:/x"),
    ("connect", "8.8.8.8:5555"), ("connect", "casa.exemplo.com:5555"), ("connect", "192.168.0.9"), ("exec-out", "sh"), (), ("shell",),
]  # fmt: skip
SHELL_PROIBIDO = [
    "", "sh", "su", "ls", "id", "reboot", "reboot bootloader", "svc power reboot", "setprop sys.qhen.usb_device_mode 1",
    "dd if=/dev/zero of=/dev/block/by-name/system_a", "fastboot flash boot x", "flash_image boot x", "bootctl set-active-boot-slot 1",
    "rm -rf /sdcard", "rm -f /sdcard/window_dump.xml", "wipe data", "recovery --wipe_data", "mount -o rw,remount /", "pm clear com.app.x",
    "pm uninstall com.app.x", "cmd package uninstall com.app.x", "am broadcast -a android.intent.action.MASTER_CLEAR",
    "settings put global adb_enabled 0", "settings put global adb_wifi_enabled 0", "cmd statusbar click-tile com.outro/.Tile",
    "getprop ro.serialno; reboot", "getprop ro.serialno\nreboot", "getprop $(reboot)", "input tap 1 2; reboot", "input tap 1 2\n",
    "input text oi; reboot", "input text $(reboot)", "input text `reboot`", "input text 'a' 'b'", "input text 'oi' && reboot",
    "ls -lAL -- /system", "ls -lAL -- '/sdcard/../data'", "ls -lAL -- /sdcard; reboot", "ls -lAL -- $(reboot)", "ls -lAL -- /sdcard/*",
    "am start -n com.a.b/.C; reboot", "am start -n 'com.a.b/.C' --ez x true", "am start -a android.intent.action.VIEW",
    "am force-stop com.app.x; reboot", "dumpsys battery set level 1", "dumpsys battery; reboot", "cat /dev/block/by-name/boot_a",
]  # fmt: skip


@pytest.mark.parametrize("args", PROIBIDOS, ids=str)
def test_adb_fora_da_lista_e_recusado(args):
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(args)


@pytest.mark.parametrize("comando", SHELL_PROIBIDO)
def test_comando_perigoso_e_recusado(comando):
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", comando))


@pytest.mark.parametrize(
    "args",
    [
        ("devices", "-l"), ("mdns", "services"), ("connect", "192.168.0.18:40123"), ("exec-out", "screencap -p"), ("reboot",),
        ("install", "-r", r"C:\x\a.apk"), ("uninstall", "com.app.x"), ("push", r"C:\a b.txt", "/sdcard/Download/a b.txt"),
        ("pull", "/sdcard/DCIM/a.jpg", r"C:\a.jpg"), ("shell", "input tap 10 1900"), ("shell", "input text 'oi%s$(reboot)'"),
        ("shell", "input keyevent KEYCODE_MOVE_END KEYCODE_DEL KEYCODE_DEL KEYCODE_FORWARD_DEL"),
        ("shell", "am start -n 'com.google.android.youtube/.app.honeycomb.Shell$HomeActivity'"),
        ("shell", "ls -lAL -- '/sdcard/Minha pasta; reboot'"), ("shell", "getprop sys.qhen.perf_mode"),
    ],
    ids=str,
)  # fmt: skip
def test_o_que_o_portal_precisa_passa(args):
    guarda.conferir(args)


def test_leitura_de_tela_so_com_comando_exato():
    guarda.conferir(("shell", guarda.LER_TELA))
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", guarda.LER_TELA + "; reboot"))


@pytest.mark.parametrize("valor", ["", "mCurrentFocus=null", "mCurrentFocus=Window{1 u0 Dialog}"])
def test_foco_desconhecido(valor):
    with pytest.raises(guarda.Bloqueado):
        guarda.foco(valor)


def _menu(pacote="com.metallic.chiaki", tela="com.metallic.chiaki/com.metallic.chiaki.main.MainActivity", appop="NONE"):
    """Copia do dumpsys do Portal com o menu do Chiaki aberto (01/01/2027), so com os numeros trocados."""
    return (
        "  Window #6 Window{5ea8bb6 u0 InputMethod}:\n"
        "    mOwnerUid=10068 showForAllUsers=false package=com.android.inputmethod.latin appop=NONE\n"
        "  Window #7 Window{aa11bb2 u0 PopupWindow:c0ffee1}:\n"
        "    mDisplayId=0 taskId=150 mSession=Session{2077d35 2553:u0a10103} mClient=android.os.BinderProxy@3d665cf\n"
        f"    mOwnerUid=10103 showForAllUsers=false package={pacote} appop={appop}\n"
        "    mAttrs={(1556,57)(343x112) gr=TOP START CENTER DISPLAY_CLIP_VERTICAL sim={state=unchanged adjust=resize}"
        " ty=APPLICATION_SUB_PANEL fmt=TRANSLUCENT surfaceInsets=Rect(28, 28 - 28, 28) (manual)\n"
        "      fl=LAYOUT_NO_LIMITS ALT_FOCUSABLE_IM WATCH_OUTSIDE_TOUCH SPLIT_TOUCH HARDWARE_ACCELERATED\n"
        "      fitTypes=STATUS_BARS NAVIGATION_BARS CAPTION_BAR IME\n"
        "      dvrrWindowFrameRateHint=true}\n"
        "    Requested w=343 h=112 mLayoutSeq=4585\n"
        f"    mParentWindow=Window{{53fb7b1 u0 {tela}}} mLayoutAttached=true\n"
        f"  Window #8 Window{{53fb7b1 u0 {tela}}}:\n"
        f"    mOwnerUid=10103 showForAllUsers=false package={pacote} appop=NONE\n"
        "  mCurrentFocus=Window{aa11bb2 u0 PopupWindow:c0ffee1}\n"
    )


def test_menu_de_app_comum_e_do_app():
    janela, pacote = guarda.foco(_menu())
    assert pacote == "com.metallic.chiaki"
    assert "PopupWindow:c0ffee1" in janela  # fechar o menu conta como mudanca de janela


@pytest.mark.parametrize("janelas", [
    _menu("com.android.settings", "com.android.settings/com.android.settings.SubSettings"),
    _menu("com.google.android.gms", "com.google.android.gms/com.google.android.gms.update.SystemUpdateActivity"),
    _menu("com.android.systemui", "NotificationShade"),
    _menu(guarda.PAINEL, f"{guarda.PAINEL}/{guarda.PAINEL}.Painel"),
    _menu("com.outro.app"),
    _menu(appop="SYSTEM_ALERT_WINDOW"),
    _menu().replace("    mParentWindow=", "    mOutra="),
    _menu().replace("package=com.metallic.chiaki", "package=null"),
    _menu() + _menu().split("  mCurrentFocus")[0],
    "  mCurrentFocus=Window{aa11bb2 u0 PopupWindow:c0ffee1}\n",
])
def test_menu_proibido_ou_sem_dono_claro(janelas):
    with pytest.raises(guarda.Bloqueado):
        guarda.foco(janelas)


@pytest.mark.parametrize("cmd", [guarda.DESCOBRIR, *guarda.CANAL.values()])
def test_canal_fechado(cmd):
    guarda.conferir(("shell", cmd))
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", cmd + " --arg outro"))


@pytest.mark.parametrize("cmd", [
    "input gamepad keyevent --duration 20 KEYCODE_BUTTON_A",
    "input gamepad keycombination -t 2000 KEYCODE_BUTTON_X KEYCODE_DPAD_UP",
    "cmd input help", guarda.texto_unicode("João e ação"),
])
def test_comandos_021(cmd):
    guarda.conferir(("shell", cmd))
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", cmd + "; reboot"))


@pytest.mark.parametrize("cmd", [
    "input gamepad keyevent --duration 19 KEYCODE_BUTTON_A",
    "input gamepad keyevent --duration 2001 KEYCODE_BUTTON_A",
    "input gamepad keyevent --duration 100 KEYCODE_HOME",
    "input gamepad keycombination -t 100 KEYCODE_BUTTON_X",
    "input gamepad keycombination -t 100 KEYCODE_BUTTON_X KEYCODE_BUTTON_X",
    "input gamepad keycombination -t 100 KEYCODE_BUTTON_X KEYCODE_POWER",
    guarda.COPIAR + "Cg==", guarda.COPIAR + "!!!", guarda.COPIAR + "YQ==" * 1000,
    "uiautomator dump /sdcard/window_dump.xml > /dev/null && cat /sdcard/window_dump.xml && rm -f /sdcard/window_dump.xml",
])
def test_recusa_comando_021(cmd):
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", cmd))


@pytest.mark.parametrize(
    "cmd",
    [
        guarda.ESTADO,
        *guarda.RAPIDO.values(),
        guarda.CENTRO,
        guarda.analogico(-100, 0, 40),
        guarda.analogico(2, -3, 1500, ["LEFT", "Y"]),
    ],
)
def test_lista_fechada_03(cmd):
    guarda.conferir(("shell", cmd))
    for alterado in (cmd + "; reboot", cmd + "\n", cmd + " --arg x"):
        with pytest.raises(guarda.Bloqueado):
            guarda.conferir(("shell", alterado))


@pytest.mark.parametrize(
    "x,y,ms", [(101, 0, 100), (-101, 0, 100), (1, 1, 39), (0, 1, 1501), (0, 0.1, 200), (True, 2, 70)]
)
def test_limites_analogico(x, y, ms):
    with pytest.raises(guarda.Bloqueado):
        guarda.analogico(x, y, ms)


@pytest.mark.parametrize(
    "parte",
    [
        "0.10 0.20",
        "0.10 0.20 && sleep 0.040",
        "0.10 0.20 && sleep 0.001; " + guarda.CENTRO,
        "0.10 0.20 && input gamepad keyevent --duration 200 KEYCODE_POWER; " + guarda.CENTRO,
        "0.10 0.20 && input gamepad keyevent --duration 2000 KEYCODE_BUTTON_A; " + guarda.CENTRO,
        "0.10 0.20 && input gamepad keyevent --duration 200 KEYCODE_BUTTON_A; reboot; " + guarda.CENTRO,
        "-1.99 0.00 && sleep 0.500; " + guarda.CENTRO,
    ],
)
def test_nao_aceita_eixo_adulterado(parte):
    with pytest.raises(guarda.Bloqueado):
        guarda.conferir(("shell", guarda.EIXO + parte))


def test_erro_no_eixo_nao_pode_ser_ocultado():
    movimento = guarda.analogico(25, 60, 250, ["A"])
    for trecho in (guarda.RETORNO, guarda.CENTRO, "rc=$?", 'exit "$rc"'):
        with pytest.raises(guarda.Bloqueado):
            guarda.conferir(("shell", movimento.replace(trecho, "")))


def test_tela_bloqueada_explica_o_motivo():
    with pytest.raises(guarda.Bloqueado, match="WAKEUP"):
        guarda.foco("  mCurrentFocus=Window{33507b4 u0 NotificationShade}\n")


def _tela(valor, pacote="com.app.x", campo="text", dono=None):
    from xml.sax.saxutils import quoteattr

    xml = f'<hierarchy><node package="{dono or pacote}" {campo}={quoteattr(valor)} /></hierarchy>'
    guarda.conferir_tela(xml, pacote)


TELAS_DE_RISCO = [
    # Ja eram bloqueadas na 0.4.0
    "Factory reset", "FACTORY DATA RESET", "factoryReset", "Master clear", "Reset phone", "Reset device", "Reset to factory",
    "Wipe data", "Wipe user data", "Erase all data", "Delete all", "Apagar tudo", "Apagar todos", "Apagar os dados", "Excluir todos",
    "Restaurar o sistema", "Restaurar dispositivo", "Padrões de fábrica", "Padrão de fábrica", "Restauração de fábrica",
    "Apagar dados", "Redefinir o dispositivo", "Redefinir tablet", "Configurações de fábrica", "Redefinição de fábrica",
    "System update", "Software update", "Firmware update", "OTA update", "Update the system", "Updater", "FOTA", "System upgrade",
    "System software update", "Atualização do sistema", "Atualização de sistema", "Atualizar o sistema", "Atualizar software",
    "Atualizações do sistema", "Instalar atualização", "Install update", "Restart now", "Reiniciar agora", "Atualizar agora",
    "Update now",
    # Passavam na 0.4.0
    "Redefinir tudo", "Redefinir", "Reset", "Reset all settings", "Redefinir configurações", "Redefinir todas as configurações",
    "Inicializar", "Inicializar o PS Portal", "Initialize", "Initialize PS Portal", "Formatar", "Limpar tudo", "Restaurar configurações padrão",
    "Restaurar padrão", "Restore default settings", "Instalar agora", "Baixar e instalar", "Download and install", "Atualizar e reiniciar",
    "Update and restart", "Restart to update", "Reiniciar para atualizar", "Atualização disponível", "Software do sistema",
    "Atualização de segurança", "Atualize o software do sistema do seu PS Portal", "Re\u00addefinir tudo", "Redefinir  TUDO!",
]  # fmt: skip


@pytest.mark.parametrize("valor", TELAS_DE_RISCO)
@pytest.mark.parametrize("campo", ["text", "content-desc", "hint"])
def test_tela_de_risco_bloqueia(valor, campo):
    with pytest.raises(guarda.Bloqueado):
        _tela(valor, campo=campo)


@pytest.mark.parametrize("valor", [
    "Prof. Otávio explica", "Chef Otaviano", "Foto tirada", "Atualizado há 2 dias", "Formato do vídeo", "Informações do sistema",
    "Atualizar", "Instalar", "Reiniciar fase", "Redefinir senha", "Limpar busca", "Inicialização rápida do jogo", "Pesquisar", "",
])  # fmt: skip
def test_palavra_comum_passa(valor):
    _tela(valor)


def test_titulo_de_video_passa_so_em_app_de_video():
    titulo = "Como fazer factory reset no PS5"
    _tela(titulo, "com.google.android.youtube")
    for pacote in ("com.android.chrome", "com.app.x", "com.playstation.qlite.qmaster"):
        with pytest.raises(guarda.Bloqueado):
            _tela(titulo, pacote)


@pytest.mark.parametrize("valor,campo,dono", [
    ("Factory reset", "text", "android"),
    ("com.sony.x:id/factory_reset", "resource-id", None),
    ("com.sony.FotaActivity", "class", None),
    ("com.android.settings", "text", None),
])
def test_app_de_video_nao_abre_brecha(valor, campo, dono):
    with pytest.raises(guarda.Bloqueado):
        _tela(valor, "com.google.android.youtube", campo, dono)
