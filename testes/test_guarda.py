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


def test_confirmacao_vale_uma_vez_e_so_para_a_mesma_acao():
    agora = [0.0]
    c = guarda.Confirmacoes(lambda: agora[0])

    def codigo(acao):
        aviso = c.exigir(acao, None)
        assert "AINDA NAO FIZ" in aviso
        return aviso.split("confirmacao='")[1].split("'")[0]

    bom = codigo("reiniciar")
    assert c.exigir("reiniciar", bom) is None
    with pytest.raises(guarda.Bloqueado):
        c.exigir("reiniciar", bom)
    with pytest.raises(guarda.Bloqueado):
        c.exigir("desinstalar X", codigo("reiniciar"))
    vencido = codigo("reiniciar")
    agora[0] = 601
    with pytest.raises(guarda.Bloqueado):
        c.exigir("reiniciar", vencido)
    with pytest.raises(guarda.Bloqueado):
        c.exigir("reiniciar", "sim")
