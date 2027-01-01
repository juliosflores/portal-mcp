"""O Portal e as ferramentas, com um adb de mentira: nenhum teste toca num aparelho."""

import asyncio
import zipfile

import pytest
from mcp import Client

from android_pilot.device import DeviceError
from portal_mcp import portal as modulo
from portal_mcp.portal import Portal
from portal_mcp.servidor import criar

CABO = "abcd1234               device product:bengal_515 model:PlayStation_Portal device:bengal_515 transport_id:26"
XIAOMI = "aaaa1111               device product:cupid model:2201123G device:cupid transport_id:3"
IMPOSTOR = "192.168.0.50:5555      device product:x model:PlayStation_Portal device:x transport_id:9"
WIFI = "192.168.0.18:40123     device product:bengal_515 model:PlayStation_Portal device:bengal_515 transport_id:30"
MDNS = "List of discovered mdns services\nadb-abcd1234-AbCdEf\t_adb-tls-connect._tcp\t192.168.0.18:40123\n"


class AdbFalso:
    """Responde como o adb e guarda tudo que foi pedido."""

    def __init__(self):
        self.aparelhos = [CABO]
        self.mdns = ""
        self.props = {"sys.qhen.usb_device_mode": "1", "sys.qhen.perf_mode": ""}
        self.apps = {"com.google.android.youtube", "com.kyozx.portalhome"}
        self.frente = "com.kyozx.portalhome"
        self.arquivos = {"/sdcard/Download/existe.txt"}
        self.feito = []
        self.toque_funciona = True
        self.painel = False
        self.guardado = None

    def __call__(self, adb, *args, timeout=15):
        serie = None
        if args[0] == "-s":
            serie, args = args[1], args[2:]
            if serie not in [linha.split()[0] for linha in self.aparelhos]:
                raise DeviceError(f"device '{serie}' not found")
        self.feito.append(args)
        return (self.responde(serie, args) or "").encode()

    def responde(self, serie, args):
        match args:
            case ("devices", "-l"):
                return "List of devices attached\n" + "\n".join(self.aparelhos) + "\n"
            case ("mdns", "services"):
                return self.mdns
            case ("connect", _):
                self.aparelhos.append(WIFI)
            case ("uninstall", p):
                self.apps.discard(p)
            case ("install", "-r", _):
                self.apps.add("org.novo.app")
                return "Success\n"
            case ("shell", "getprop ro.serialno"):
                return "outro" if serie == "192.168.0.50:5555" else "abcd1234\n"
            case ("shell", c) if c.startswith("getprop "):
                return self.props.get(c[8:], "") + "\n"
            case ("shell", "cmd statusbar expand-settings"):
                self.painel = True
                if self.guardado:
                    self.tocar(self.guardado)
                self.guardado = None
            case ("shell", "cmd statusbar collapse"):
                self.painel = False
            case ("shell", c) if c.startswith("cmd statusbar click-tile"):
                # Como no Portal: com o painel fechado o toque fica guardado.
                if self.painel:
                    self.tocar(c)
                else:
                    self.guardado = c
            case ("shell", "pm list packages -3"):
                return "".join(f"package:{a}\n" for a in sorted(self.apps))
            case ("shell", c) if c.startswith("cmd package query-activities"):
                return "".join(f"    {a}/.Main\n" for a in sorted(self.apps))
            case ("shell", c) if c.startswith("am start -n "):
                self.frente = c[12:].strip("'").split("/")[0]
            case ("shell", "dumpsys window"):
                return f"  mCurrentFocus=Window{{1 u0 {self.frente}/.Main}}\n"
            case ("shell", c) if c.startswith("ls -lLd -- "):
                if c[11:].strip("'") not in self.arquivos:
                    raise DeviceError("ls: x: No such file or directory")

    def tocar(self, comando):
        if not self.toque_funciona:
            return
        prop = "sys.qhen.usb_device_mode" if "UsbMode" in comando else "sys.qhen.perf_mode"
        self.props[prop] = "0" if self.props[prop] == "1" else "1"
        if prop.endswith("usb_device_mode") and self.props[prop] == "0":
            self.aparelhos = [a for a in self.aparelhos if a != CABO]

    def toques(self):
        return [a for a in self.feito if a[0] == "shell" and "click-tile" in a[1]]


@pytest.fixture
def adb(monkeypatch):
    falso = AdbFalso()
    monkeypatch.setattr(modulo, "_run", falso)
    monkeypatch.setattr(modulo, "SERIE", "abcd1234")
    monkeypatch.setattr(modulo, "_resolve_adb", lambda _: "adb")
    monkeypatch.setattr(modulo.time, "sleep", lambda _: None)
    relogio = iter(range(10**6))
    monkeypatch.setattr(modulo.time, "monotonic", lambda: next(relogio))
    return falso


def usar(portal, nome, **argumentos):
    async def roda():
        async with Client(criar(portal)) as cliente:
            return await cliente.call_tool(nome, argumentos)

    r = asyncio.run(roda())
    return r.is_error, r.content[0].text


def duas_vezes(portal, nome, **argumentos):
    """A chamada que so avisa e a que faz, no mesmo servidor."""

    async def roda():
        async with Client(criar(portal)) as cliente:
            aviso = (await cliente.call_tool(nome, argumentos)).content[0].text
            meio = list(portal_feito(portal))
            codigo = aviso.split("confirmacao='")[1].split("'")[0]
            r = await cliente.call_tool(nome, {**argumentos, "confirmacao": codigo})
            return aviso, meio, r.is_error, r.content[0].text

    return asyncio.run(roda())


def portal_feito(_):
    return modulo._run.feito


class TestConexao:
    def test_nunca_pega_outro_celular_nem_impostor(self, adb):
        adb.aparelhos = [XIAOMI, IMPOSTOR, CABO]
        assert Portal().connect()[1] == "abcd1234"
        adb.aparelhos = [XIAOMI, IMPOSTOR]
        with pytest.raises(DeviceError, match="USB Hub"):
            Portal().connect()

    def test_sem_numero_de_serie_nao_escolhe_sozinho(self, adb, monkeypatch):
        monkeypatch.setattr(modulo, "SERIE", "")
        with pytest.raises(DeviceError, match="serie.txt"):
            Portal().tap(1, 2)
        assert adb.feito in ([], [("devices", "-l")])

    def test_sem_cabo_acha_sozinho_pelo_wifi(self, adb):
        adb.aparelhos, adb.mdns = [], MDNS
        p = Portal()
        assert p.connect()[1] == "192.168.0.18:40123"
        assert p.conexao() == "Wi-Fi"

    def test_ignora_anuncio_de_outro_aparelho(self, adb):
        adb.aparelhos, adb.mdns = [], MDNS.replace("abcd1234", "outro")
        with pytest.raises(DeviceError):
            Portal().connect()
        assert not [a for a in adb.feito if a[0] == "connect"]

    def test_troca_do_cabo_para_o_wifi(self, adb):
        adb.mdns = MDNS
        p = Portal()
        p.connect()
        assert p.usar("wifi") == "Wi-Fi"
        assert p.usar("cabo") == "cabo"

    def test_se_cair_no_meio_nao_repete_a_acao(self, adb):
        p = Portal()
        p.connect()
        adb.aparelhos = []
        with pytest.raises(DeviceError, match="Confira a tela"):
            p.tap(1, 2)
        assert ("shell", "input tap 1 2") not in adb.feito


class TestQhen:
    def test_desempenho_toca_uma_vez_e_confere(self, adb):
        assert usar(Portal(), "desempenho", ligado=True) == (False, "Desempenho ligado")
        assert usar(Portal(), "desempenho", ligado=True) == (False, "Desempenho ligado")
        assert len(adb.toques()) == 1

    def test_toque_guardado_pelo_android_nao_vira_dois(self, adb):
        adb.guardado = "cmd statusbar click-tile com.qhen/.PerfModeTileService"
        assert usar(Portal(), "desempenho", ligado=True) == (False, "Desempenho ligado")
        assert adb.toques() == [] and adb.painel is False

    def test_toque_sem_efeito_vira_erro_e_nao_repete(self, adb):
        adb.toque_funciona = False
        erro, texto = usar(Portal(), "desempenho", ligado=True)
        assert erro and "nao mudou" in texto
        assert len(adb.toques()) == 1

    def test_dualsense_pelo_cabo_pede_para_aceitar(self, adb):
        erro, texto = usar(Portal(), "usb_hub", modo="DualSense")
        assert erro and "reconectar" in texto
        assert adb.toques() == []
        erro, texto = usar(Portal(), "usb_hub", modo="DualSense", aceito_perder_o_cabo=True)
        assert not erro and "como esperado" in texto
        assert len(adb.toques()) == 1

    def test_dualsense_pelo_wifi_confere(self, adb):
        adb.aparelhos = [WIFI]
        assert usar(Portal(), "usb_hub", modo="DualSense") == (False, "USB Hub em DualSense. Controles e luz de volta.")


class TestAcoesSerias:
    def test_reiniciar_so_depois_do_codigo(self, adb):
        aviso, meio, erro, _ = duas_vezes(Portal(), "reiniciar")
        assert "AINDA NAO FIZ" in aviso and ("reboot",) not in meio
        assert not erro and adb.feito.count(("reboot",)) == 1

    def test_instalar_mostra_o_hash_e_so_instala_depois(self, adb, tmp_path):
        apk = tmp_path / "a.apk"
        with zipfile.ZipFile(apk, "w") as z:
            z.writestr("AndroidManifest.xml", "x")
        aviso, meio, erro, texto = duas_vezes(Portal(), "instalar_apk", arquivo_no_pc=str(apk))
        assert "SHA-256" in aviso and not [a for a in meio if a[0] == "install"]
        assert not erro and texto == "Instalado: org.novo.app"

    def test_apk_falso_e_recusado(self, adb, tmp_path):
        apk = tmp_path / "a.apk"
        apk.write_text("nada")
        assert usar(Portal(), "instalar_apk", arquivo_no_pc=str(apk))[0]

    def test_desinstalar(self, adb):
        aviso, meio, erro, _ = duas_vezes(Portal(), "desinstalar_app", app="YouTube")
        assert "apagar login" in aviso and not [a for a in meio if a[0] == "uninstall"]
        assert not erro and "com.google.android.youtube" not in adb.apps

    def test_nao_tira_a_tela_inicial(self, adb):
        assert usar(Portal(), "desinstalar_app", app="com.kyozx.portalhome")[0]


class TestAppsEArquivos:
    def test_abre_pelo_apelido(self, adb):
        assert usar(Portal(), "abrir_app", app="youtube") == (False, "YouTube aberto e na frente")

    def test_enviar_nao_passa_por_cima(self, adb, tmp_path):
        (tmp_path / "existe.txt").write_text("x")
        (tmp_path / "novo.txt").write_text("x")
        assert usar(Portal(), "enviar_arquivo", arquivo_no_pc=str(tmp_path / "existe.txt"))[0]
        assert not [a for a in adb.feito if a[0] == "push"]
        erro, texto = usar(Portal(), "enviar_arquivo", arquivo_no_pc=str(tmp_path / "novo.txt"))
        assert not erro and "/sdcard/Download/novo.txt" in texto

    def test_buscar_nao_passa_por_cima_nem_sai_do_sdcard(self, adb, tmp_path):
        (tmp_path / "a.txt").write_text("meu")
        assert usar(Portal(), "buscar_arquivo", caminho="/sdcard/a.txt", pasta_no_pc=str(tmp_path))[0]
        assert usar(Portal(), "buscar_arquivo", caminho="/sdcard/../data/a", pasta_no_pc=str(tmp_path))[0]
        assert not [a for a in adb.feito if a[0] == "pull"]

    def test_nao_existe_ferramenta_de_comando_livre(self, adb):
        async def nomes():
            async with Client(criar(Portal())) as cliente:
                return {t.name for t in (await cliente.list_tools()).tools}

        assert asyncio.run(nomes()) == {
            "snapshot", "screenshot", "tap", "swipe", "type", "key", "estado", "video", "apps", "abrir_app",
            "fechar_app", "instalar_apk", "desinstalar_app", "ver_pasta", "enviar_arquivo", "buscar_arquivo",
            "usb_hub", "desempenho", "reconectar", "ligar_depuracao_wifi", "reiniciar",
        }  # fmt: skip
