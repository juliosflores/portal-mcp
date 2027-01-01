"""O Portal e as ferramentas, com um adb de mentira: nenhum teste toca num aparelho."""

import asyncio
import zipfile

import pytest
from mcp import Client

from android_pilot.device import DeviceError
from portal_mcp import __version__, guarda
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
        self.tela = '<hierarchy><node package="com.kyozx.portalhome" text="Apps"/></hierarchy>'
        self.feito = []
        self.toque_funciona = True
        self.resposta = "Result: Bundle[{portal=OK}]"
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
            case ("shell", guarda.DESCOBRIR):
                return f"package:{guarda.PAINEL}" if guarda.PAINEL in self.apps else ""
            case ("shell", c) if c in guarda.CANAL.values():
                return self.resposta
            case ("shell", c) if c.startswith("df -k "):
                return "Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/x 7000000 1000000 6000000 15% /storage/emulated\n"
            case ("shell", "pm list packages -3"):
                return "".join(f"package:{a}\n" for a in sorted(self.apps))
            case ("shell", c) if c.startswith("cmd package query-activities"):
                return "".join(f"    {a}/.Main\n" for a in sorted(self.apps))
            case ("shell", c) if c.startswith("am start -n "):
                self.frente = c[12:].strip("'").split("/")[0]
            case ("shell", guarda.LER_TELA):
                return self.tela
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
def adb(monkeypatch, tmp_path):
    falso = AdbFalso()
    falso.avisos = []
    falso.aceitar = False

    def perguntar(acao):
        falso.avisos.append(acao)
        return falso.aceitar

    monkeypatch.setattr(modulo.confirmar, "perguntar", perguntar)
    monkeypatch.setattr(modulo, "_run", falso)
    monkeypatch.setattr(modulo, "SERIE", "abcd1234")
    monkeypatch.setattr(modulo, "TAILSCALE", tmp_path / "tailscale.txt")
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

    def test_troca_de_rede_anuncia_com_numero_no_nome(self, adb):
        novo = "adb-abcd1234-AbCdEf (2)\t_adb-tls-connect._tcp\t192.168.0.18:35495\n"
        adb.aparelhos, adb.mdns = [], MDNS.replace("adb-abcd", novo + "adb-abcd", 1)
        assert Portal().enderecos_wifi() == ["192.168.0.18:35495", "192.168.0.18:40123"]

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
    def test_reiniciar_exige_novo_sim_a_cada_vez(self, adb):
        p = Portal()
        assert usar(p, "reiniciar")[0]
        assert ("reboot",) not in adb.feito
        adb.aceitar = True
        assert not usar(p, "reiniciar")[0]
        adb.aceitar = False
        assert usar(p, "reiniciar")[0]
        assert len(adb.avisos) == 3 and adb.feito.count(("reboot",)) == 1

    def test_wifi(self, adb):
        comando = ("shell", "settings put global adb_wifi_enabled 1")
        assert usar(Portal(), "ligar_depuracao_wifi")[0]
        assert comando not in adb.feito
        adb.aceitar = True
        adb.mdns = MDNS
        assert not usar(Portal(), "ligar_depuracao_wifi")[0]
        assert adb.feito.count(comando) == 1

    def test_instalar_mostra_o_hash_e_so_instala_depois(self, adb, tmp_path):
        apk = tmp_path / "a.apk"
        with zipfile.ZipFile(apk, "w") as z:
            z.writestr("AndroidManifest.xml", "x")
        assert usar(Portal(), "instalar_apk", arquivo_no_pc=str(apk))[0]
        assert "SHA-256" in adb.avisos[0] and not [a for a in adb.feito if a[0] == "install"]
        adb.aceitar = True
        assert usar(Portal(), "instalar_apk", arquivo_no_pc=str(apk)) == (False, "Instalado: org.novo.app")

    def test_troca_de_apk(self, adb, tmp_path, monkeypatch):
        apk = tmp_path / "a.apk"

        def trocar(valor):
            with zipfile.ZipFile(apk, "w") as z:
                z.writestr("AndroidManifest.xml", valor)
            return True

        trocar("original")
        monkeypatch.setattr(modulo.confirmar, "perguntar", trocar)
        with pytest.raises(guarda.Bloqueado, match="mudou"):
            Portal()._adb("install", "-r", str(apk))
        assert not [a for a in adb.feito if a[0] == "install"]

    def test_apk_falso_e_recusado(self, adb, tmp_path):
        apk = tmp_path / "a.apk"
        apk.write_text("nada")
        assert usar(Portal(), "instalar_apk", arquivo_no_pc=str(apk))[0]

    def test_desinstalar(self, adb):
        assert usar(Portal(), "desinstalar_app", app="YouTube")[0]
        assert "apagar login" in adb.avisos[0] and not [a for a in adb.feito if a[0] == "uninstall"]
        adb.aceitar = True
        assert not usar(Portal(), "desinstalar_app", app="YouTube")[0]
        assert "com.google.android.youtube" not in adb.apps

    def test_nao_tira_a_tela_inicial(self, adb):
        assert usar(Portal(), "desinstalar_app", app="com.kyozx.portalhome")[0]


class TestAppsEArquivos:
    def test_abre_pelo_apelido(self, adb):
        assert usar(Portal(), "abrir_app", app="youtube") == (False, "YouTube aberto e na frente")

    def test_jogar_pede_ao_app_e_respeita_a_pausa(self, adb, monkeypatch):
        adb.apps.add(guarda.PAINEL)
        feitos = []
        monkeypatch.setattr(Portal, "menu", lambda self: {guarda.PAINEL: f"{guarda.PAINEL}/.Painel"})
        monkeypatch.setattr(Portal, "abrir", lambda self, pacote: feitos.append(pacote) or True)
        janela = "mCurrentFocus=Window{1 u0 " + guarda.JOGO_NO_PAINEL + "main.MainActivity}"
        respostas = iter(["Result: Bundle[{portal=OK}]", janela, "Result: Bundle[{portal=PAUSA}]", "Error: sem o metodo"])
        monkeypatch.setattr(Portal, "shell", lambda self, cmd: guarda.conferir(("shell", cmd)) or feitos.append(cmd) or next(respostas))
        assert usar(Portal(), "jogar", tela="consoles") == (False, "Aberto: consoles. Veja com screenshot.")
        assert feitos[:2] == [guarda.PAINEL, guarda.TELAS_DO_JOGO["consoles"]]
        erro, texto = usar(Portal(), "jogar")
        assert erro and "pausado" in texto
        erro, texto = usar(Portal(), "jogar")
        assert erro and "nao tem o jogo dentro" in texto

    def test_funcoes_do_app(self, adb, monkeypatch):
        feitos, respostas = [], ["OK", "OK", "OK 1.5;30:80:0:0,15:81:1:1", "OK", "OK", "PAUSA", "SEM_PERMISSAO", "RECUSADO"]
        monkeypatch.setattr(Portal, "shell", lambda self, cmd: guarda.conferir(("shell", cmd)) or feitos.append(cmd) or "Result: Bundle[{portal=" + respostas.pop(0) + "}]")
        assert usar(Portal(), "modo_filme", ligar=True, brilho=30) == (False, "Modo filme ligado, brilho em 30%")
        assert usar(Portal(), "hora_de_dormir", minutos=30) == (False, "Vai pausar daqui a 30 min")
        erro, texto = usar(Portal(), "historico_bateria")
        assert not erro and "1.5% por hora" in texto and "15 min atras: 81% carregando tela acesa" in texto
        assert usar(Portal(), "ajuste_app", alerta_80=True, idioma="pt-BR") == (False, "alerta: ligado; idioma: pt-BR")
        pedidos = ("filme-30", "dormir-30", "bateria", "alerta-sim", "idioma-pt-BR")
        assert feitos == [guarda.AJUSTES_DO_PAINEL[p] for p in pedidos]
        for trecho in ("pausado", "permissao", "recusou"):
            erro, texto = usar(Portal(), "modo_filme", ligar=False)
            assert erro and trecho in texto
        assert usar(Portal(), "hora_de_dormir", minutos=7)[0]

    @pytest.mark.parametrize("pedido", ["abrir-calibrar", "abrir-atividade", "pausa-nao", "historico", "filme-5", "dormir-999", "filme-30; reboot", ""])
    def test_o_dono_guarda_calibrar_e_a_pausa(self, pedido):
        with pytest.raises(guarda.Bloqueado):
            guarda.conferir(("shell", f"content call --uri content://{guarda.PAINEL} --method ajuste --arg {pedido}"))

    def test_so_as_tres_telas_do_jogo(self):
        base = f"content call --uri content://{guarda.PAINEL} --method jogo --arg "
        guarda.conferir(("shell", base + "consoles"))
        for arg in ("calibrar", "consoles; reboot", "", "consoles jogar"):
            with pytest.raises(guarda.Bloqueado):
                guarda.conferir(("shell", base + arg))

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
            "snapshot", "screenshot", "tap", "swipe", "type", "key", "estado", "video", "apps", "abrir_app", "jogar", "modo_filme", "hora_de_dormir",
            "historico_bateria", "ajuste_app", "tela_de_teste",
            "fechar_app", "instalar_apk", "desinstalar_app", "ver_pasta", "enviar_arquivo", "buscar_arquivo",
            "criar_pasta", "mover_arquivo", "abrir_link", "ps5_na_rede",
            "usb_hub", "desempenho", "reconectar", "ligar_depuracao_wifi", "reiniciar", "controle", "treino", "diagnostico", "analogico", "quadros", "tailscale", "tempo_de_tela",
            "brilho", "volume", "testar_rede", "erros_recentes", "sequencia", "pronto_para_jogar",
            "gravar_tela", "bluetooth", "por_que_fechou", "midia", "arrastar", "testar_cabo",
        }  # fmt: skip


class TestTravaTela:
    @pytest.mark.parametrize(
        "entrada",
        [
            "input tap 10 10",
            "input swipe 0 0 1 1 500",
            "input keyevent KEYCODE_ENTER",
            "input keyevent KEYCODE_BUTTON_A",
            "input keyevent KEYCODE_DPAD_CENTER",
            "input text ok",
            "input keyevent KEYCODE_MOVE_END KEYCODE_DEL",
        ],
    )
    def test_configuracoes_bloqueia_ate_comando_direto(self, adb, entrada):
        adb.frente = "com.android.settings"
        with pytest.raises(guarda.Bloqueado):
            Portal().shell(entrada)
        assert ("shell", entrada) not in adb.feito

    @pytest.mark.parametrize(
        "sinal",
        [
            'text="Apagar tudo"',
            'content-desc="Atualização do software do sistema"',
            'text="Restaurar padrão de fábrica"',
            'text="Factory data reset"',
            'resource-id="android:id/master_clear_confirm"',
            'text="Erase all data"',
            'text="System update"',
            'text="Instalar atualização"',
            'text="Atualizar o sistema"',
        ],
    )
    def test_dialogo_em_outro_app(self, adb, sinal):
        adb.tela = adb.tela.replace("/>", f'><node package="{adb.frente}" {sinal}/></node>')
        erro, texto = usar(Portal(), "tap", x=1, y=2, hold=True)
        assert erro and "bloqueada" in texto
        assert not any(a[1].startswith("input ") for a in adb.feito)

    @pytest.mark.parametrize(
        "xml",
        [
            "",
            "<hierarchy>",
            "<hierarchy/>",
            "<hierarchy><node/></hierarchy>",
            '<hierarchy><node package="com.outro"/></hierarchy>',
        ],
    )
    def test_falha_fechada(self, adb, xml):
        adb.tela = xml
        with pytest.raises(guarda.Bloqueado):
            Portal().tap(1, 2)
        assert ("shell", "input tap 1 2") not in adb.feito

    def test_mudanca_durante_leitura(self, adb, monkeypatch):
        p = Portal()
        shell = p.shell

        def troca(cmd):
            if cmd == guarda.LER_TELA:
                adb.frente = "com.outro.app"
            return shell(cmd)

        monkeypatch.setattr(p, "shell", troca)
        with pytest.raises(guarda.Bloqueado, match="mudou"):
            p.key("ENTER")
        assert ("shell", "input keyevent KEYCODE_ENTER") not in adb.feito

    def test_tela_normal_e_nova_verificacao(self, adb):
        p = Portal()
        p.tap(1, 2)
        assert adb.feito[-4:] == [
            ("shell", x) for x in ("dumpsys window", guarda.LER_TELA, "dumpsys window", "input tap 1 2")
        ]
        adb.frente = "com.sony.systemupdate"
        with pytest.raises(guarda.Bloqueado):
            p.tap(1, 2)
        assert adb.feito.count(("shell", "input tap 1 2")) == 1

    def test_saida_disponivel(self, adb):
        adb.frente = "com.android.settings"
        for tecla in ("HOME", "BACK", "WAKEUP", "SLEEP"):
            Portal().key(tecla)
            assert adb.feito[-1] == ("shell", "input keyevent KEYCODE_" + tecla)


class TestPainel:
    @pytest.mark.parametrize("resposta", ["Result: Bundle[{portal=PAUSA}]", "", "erro", "OK"])
    def test_pausa_ou_falha(self, adb, resposta):
        adb.apps.add(guarda.PAINEL)
        adb.resposta = resposta
        p = Portal()
        for args in [("shell", "input tap 1 2"), ("reboot",), ("exec-out", "screencap -p"),
                     ("shell", "pm list packages -3"), ("shell", "cmd statusbar expand-settings")]:
            with pytest.raises(guarda.Bloqueado):
                p._adb(*args)
            assert args not in adb.feito
        assert not adb.avisos
        adb.resposta = "Result: Bundle[{portal=OK}]"
        p.tap(1, 2)
        assert ("shell", "input tap 1 2") in adb.feito

    def test_pausa_durante_confirmacao(self, adb, monkeypatch):
        adb.apps.add(guarda.PAINEL)

        def pausar(acao):
            adb.resposta = "Result: Bundle[{portal=PAUSA}]"
            return True

        monkeypatch.setattr(modulo.confirmar, "perguntar", pausar)
        with pytest.raises(guarda.Bloqueado, match="pausado"):
            Portal()._adb("reboot")
        assert ("reboot",) not in adb.feito

    def test_painel_so_local(self, adb):
        adb.apps.add(guarda.PAINEL)
        adb.frente = guarda.PAINEL
        p = Portal()
        with pytest.raises(guarda.Bloqueado, match="local"):
            p.tap(1, 2)
        with pytest.raises(guarda.Bloqueado):
            p.fechar(guarda.PAINEL)
        with pytest.raises(guarda.Bloqueado):
            p._adb("uninstall", guarda.PAINEL)


class TestNovidades:
    def test_jogo(self, adb):
        p = Portal()
        assert not usar(p, "controle", botoes=["a"], duracao_ms=500)[0]
        assert adb.feito[-1][1] == "input gamepad keyevent --duration 500 KEYCODE_BUTTON_A"
        assert not usar(p, "controle", botoes=["L1", "X"])[0]
        assert adb.feito[-1][1] == "input gamepad keycombination -t 120 KEYCODE_BUTTON_L1 KEYCODE_BUTTON_X"
        adb.frente = "com.android.settings"
        assert usar(p, "controle", botoes=["A"])[0]
        assert len([a for a in adb.feito if a[1].startswith(guarda.JOGO)]) == 2

    @pytest.mark.parametrize("botoes", [[], ["HOME"], ["A", "a"], ["L1","X","A","B","R1"], ["X; reboot"]])
    def test_botoes_invalidos(self, adb, botoes):
        assert usar(Portal(), "controle", botoes=botoes)[0]
        assert not [a for a in adb.feito if a[1].startswith(guarda.JOGO)]

    @pytest.mark.parametrize("senha,foco,painel,copia,ok", [
        ("true","true",True,True,False), ("false","false",True,True,False),
        ("false","true",False,True,False), ("false","true",True,False,False),
        ("false","true",True,True,True),
    ])
    def test_acentos(self, adb, monkeypatch, senha, foco, painel, copia, ok):
        if painel:
            adb.apps.add(guarda.PAINEL)
        adb.tela = (f'<hierarchy><node class="android.widget.EditText" package="{adb.frente}" '
                    f'focused="{foco}" password="{senha}"/></hierarchy>')
        antigo = adb.responde

        def responder(serie, args):
            if args[1].startswith(guarda.COPIAR):
                return "Result: Bundle[{portal=OK}]" if copia else "Falha"
            return antigo(serie, args)

        monkeypatch.setattr(adb, "responde", responder)
        erro, _ = usar(Portal(), "type", text="João")
        assert erro != ok
        assert (("shell", "input keyevent KEYCODE_PASTE") in adb.feito) == ok
        if senha == "true" or foco == "false" or not painel:
            assert not [a for a in adb.feito if a[1].startswith(guarda.COPIAR)]

    def test_snapshot_filtrado(self, adb):
        adb.tela = ('<hierarchy><node bounds="[0,0][400,800]">'
                    '<node text="Outro" clickable="true" bounds="[0,0][100,50]"/>'
                    '<node text="Ações" clickable="true" bounds="[0,60][100,100]"/></node></hierarchy>')
        erro, texto = usar(Portal(), "snapshot", buscar="acoes")
        assert not erro and "e2 " in texto and "Ações" in texto and "Outro" not in texto

    def test_diagnostico(self, adb):
        erro, texto = usar(Portal(), "diagnostico")
        assert not erro and f"Portal MCP {__version__}" in texto and "ausente" in texto and "abcd1234" not in texto

    def test_diagnostico_mostra_so_o_modelo_do_controle(self, adb):
        antigo = adb.responde

        def responder(serie, args):
            if args == ("shell", guarda.CONTROLES):
                return "  Identifier: bus=0x0003, vendor=0x054c, product=0x0ce6, version=0x8111, uniqueId=aa:bb:cc:dd:ee:ff\n"
            return antigo(serie, args)

        adb.responde = responder
        erro, texto = usar(Portal(), "diagnostico")
        assert not erro and "054c:0ce6" in texto and "aa:bb" not in texto


@pytest.mark.parametrize("tela", ["Painel", "Calibrar", "Testar"])
def test_pc_nao_toca_no_painel_nem_na_calibracao(tela):
    with pytest.raises(guarda.Bloqueado):
        guarda.foco(f"  mCurrentFocus=Window{{1a u0 {guarda.PAINEL}/{guarda.PAINEL}.{tela}}}")


@pytest.mark.parametrize("tela", ["main.MainActivity", "jogar.JogarActivity", "stream.StreamActivity"])
def test_pc_toca_no_jogo_que_mora_no_painel(tela):
    janela = f"  mCurrentFocus=Window{{1a u0 {guarda.PAINEL}/com.metallic.chiaki.{tela}}}"
    assert guarda.foco(janela)[1] == guarda.PAINEL


@pytest.mark.parametrize("tela", ["com.metallic.chiakix.Falso", "org.portalmcp.painel.com.metallic.chiaki.X"])
def test_nome_parecido_com_o_do_jogo_nao_passa(tela):
    with pytest.raises(guarda.Bloqueado):
        guarda.foco(f"  mCurrentFocus=Window{{1a u0 {guarda.PAINEL}/{tela}}}")


def test_xml_invalido_da_erro_claro(adb):
    adb.tela = "<hierarchy>"
    erro, msg = usar(Portal(), "snapshot")
    assert erro and "incompleta" in msg


def test_pausa_enquanto_confere_tela(adb, monkeypatch):
    adb.apps.add(guarda.PAINEL)
    antigo = adb.responde

    def responder(serie, args):
        if args == ("shell", guarda.LER_TELA):
            adb.resposta = "Result: Bundle[{portal=PAUSA}]"
        return antigo(serie, args)

    monkeypatch.setattr(adb, "responde", responder)
    with pytest.raises(guarda.Bloqueado, match="pausado"):
        Portal().tap(1, 2)
    assert ("shell", "input tap 1 2") not in adb.feito


class TestVersao03:
    def test_analogico_e_botoes(self, adb):
        p = Portal()
        erro, _ = usar(p, "analogico", x=-40, y=70, duracao_ms=300, botoes=["L1", "X"])
        assert not erro
        cmd = adb.feito[-1][1]
        assert cmd.startswith(guarda.EIXO + "-0.40 0.70 && input gamepad keycombination -t 300")
        assert cmd.endswith("KEYCODE_BUTTON_L1 KEYCODE_BUTTON_X" + guarda.RETORNO)
        assert ("shell", guarda.LER_TELA) in adb.feito

    def test_analogico_bloqueado(self, adb):
        adb.frente = "com.android.settings"
        assert usar(Portal(), "analogico", x=30, y=-30)[0]
        assert not [a for a in adb.feito if a[1].startswith(guarda.EIXO)]

    @pytest.mark.parametrize("resposta", ["PAUSA", "OK\nPORTAL_MCP_03 tela PAUSA", "FALHA"])
    def test_canal_rapido_nao_libera_erro(self, adb, monkeypatch, resposta):
        adb.apps.add(guarda.PAINEL)
        antigo = adb.responde

        def responder(serie, args):
            if args == ("shell", guarda.RAPIDO["tela"]):
                return "  PORTAL_MCP_03 tela " + resposta
            return antigo(serie, args)

        monkeypatch.setattr(adb, "responde", responder)
        assert usar(Portal(), "analogico", x=0, y=90)[0]
        assert not [a for a in adb.feito if a[1].startswith(guarda.EIXO)]
        assert ("shell", guarda.CANAL["tela"]) not in adb.feito

    def test_pausa_na_segunda_consulta(self, adb, monkeypatch):
        adb.apps.add(guarda.PAINEL)
        antigo = adb.responde
        respostas = iter(["OK", "PAUSA"])

        def responder(serie, args):
            if args == ("shell", guarda.RAPIDO["tela"]):
                return "PROVIDER\n    PORTAL_MCP_03 tela " + next(respostas)
            return antigo(serie, args)

        monkeypatch.setattr(adb, "responde", responder)
        with pytest.raises(guarda.Bloqueado, match="pausado"):
            Portal().tap(1, 2)
        assert ("shell", "input tap 1 2") not in adb.feito

    def test_estado_privado(self, adb, monkeypatch):
        antigo = adb.responde

        def responder(serie, args):
            if args == ("shell", guarda.ESTADO):
                return guarda.SEPARADOR.join(
                    [
                        "  level: 70",
                        "",
                        "",
                        'Wifi is connected to "RedeTeste"\nIP: /192.168.0.33, RSSI: -55, Frequency: 5500MHz',
                        "mWakefulness=Awake",
                        "mCurrentFocus=Window{1 u0 com.kyozx.portalhome/.Main}",
                        "1",
                        "0",
                    ]
                )
            return antigo(serie, args)

        monkeypatch.setattr(adb, "responde", responder)
        p = Portal()
        erro, r = usar(p, "estado")
        assert not erro and "70%" in r and "RedeTeste" not in r and "192.168" not in r and "-55" in r
        assert adb.feito.count(("shell", guarda.ESTADO)) == 1
        assert "RedeTeste" in usar(p, "estado", incluir_rede=True)[1]

    def test_video_muda_de_app(self, adb, monkeypatch):
        p = Portal()
        apps = iter(["org.app.um", "org.app.dois"])
        monkeypatch.setattr(p, "na_frente", lambda: next(apps))
        erro, r = usar(p, "video")
        assert erro and "mudou" in r
