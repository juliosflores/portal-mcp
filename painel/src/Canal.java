package org.portalmcp.painel;

import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.os.*;
import java.util.Map;

public final class Canal extends ContentProvider {
    private static final Map<String,String> TIPOS = Map.of(
        "texto","Texto Unicode", "ler","Consulta", "tela","Controle da tela", "apps","Aplicativos",
        "arquivo","Transferência", "sistema","Sistema", "jogo","Abrir o jogo", "ajuste","Ajuste do app", "teste","Teste de conexão");

    public boolean onCreate() { return true; }

    // O serviço de atividades já está em execução. Evita iniciar o utilitário
    // content a cada consulta. Não aceita texto nem altera a permissão local.
    @Override public void dump(java.io.FileDescriptor fd, java.io.PrintWriter out, String[] args) {
        int uid = Binder.getCallingUid();
        // ActivityThread entrega o dump na thread principal com o UID do app.
        if (uid != android.os.Process.myUid() && uid != 1000 && uid != 2000) return;
        SharedPreferences p = getContext().getSharedPreferences(Acesso.PREF, 0);
        boolean pausa = Acesso.pausado(p);
        String tipo = "teste";
        if (args != null && args.length >= 2 && "portal".equals(args[args.length - 2])) {
            tipo = args[args.length - 1];
            if (!TIPOS.containsKey(tipo) || "texto".equals(tipo) || "jogo".equals(tipo) || "ajuste".equals(tipo)) return;
        }
        if (!"teste".equals(tipo)) registrar(p, tipo, pausa);
        out.println("PORTAL_MCP_03 " + tipo + " " + (pausa ? "PAUSA" : "OK"));
    }

    private void registrar(SharedPreferences p, String metodo, boolean pausa) {
        Acesso.registrar(p, TIPOS.get(metodo), pausa);
    }

    /** So os numeros: dentro do app de jogo o nome termina em "-com-jogoN", e o PC aceita apenas "1.2.3". */
    private String versaoDoApp() {
        try {
            String nome = getContext().getPackageManager().getPackageInfo(getContext().getPackageName(), 0).versionName;
            java.util.regex.Matcher m = java.util.regex.Pattern.compile("^\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}").matcher(nome == null ? "" : nome);
            return m.find() ? m.group() : "0.0.0";
        } catch (android.content.pm.PackageManager.NameNotFoundException e) {
            return "0.0.0";
        }
    }

    @Override public Bundle call(String metodo, String arg, Bundle extras) {
        if (Binder.getCallingUid() != 2000 || !TIPOS.containsKey(metodo))
            throw new SecurityException("Pedido não autorizado");
        SharedPreferences p = getContext().getSharedPreferences(Acesso.PREF, 0);
        if ("teste".equals(metodo)) {
            Bundle versao = new Bundle();
            versao.putString("portal", Acesso.pausado(p) ? "PAUSA" : "OK_" + versaoDoApp());
            return versao;
        }
        boolean pausa = Acesso.pausado(p);
        registrar(p, metodo, pausa);
        if (!pausa && "texto".equals(metodo)) {
            if (arg == null || arg.length() > 4096 || !arg.matches("[a-zA-Z0-9+/]+={0,2}"))
                throw new IllegalArgumentException();
            byte[] raw = android.util.Base64.decode(arg, android.util.Base64.NO_WRAP);
            String valor = new String(raw, java.nio.charset.StandardCharsets.UTF_8);
            if (valor.isEmpty() || valor.codePoints().anyMatch(Character::isISOControl))
                throw new IllegalArgumentException();
            ClipData clip = ClipData.newPlainText("Portal MCP", valor);
            PersistableBundle hint = new PersistableBundle();
            hint.putBoolean(ClipDescription.EXTRA_IS_SENSITIVE, true);
            clip.getDescription().setExtras(hint);
            getContext().getSystemService(ClipboardManager.class).setPrimaryClip(clip);
        }
        if (!pausa && "jogo".equals(metodo)) abrirJogo(arg);
        Bundle b = new Bundle();
        b.putString("portal", pausa ? "PAUSA" : "ajuste".equals(metodo) ? ajustar(arg) : "OK");
        return b;
    }
    /** Funcoes do painel a pedido do PC. Calibrar, liberar a pausa e o historico de pedidos ficam de fora de proposito. */
    private String ajustar(String pedido) {
        if (pedido == null || !pedido.matches("[a-z]+(-[A-Za-z0-9-]{1,10})?")) throw new IllegalArgumentException();
        int corte = pedido.indexOf('-');
        String nome = corte < 0 ? pedido : pedido.substring(0, corte), valor = corte < 0 ? "" : pedido.substring(corte + 1);
        Context c = getContext();
        long id = Binder.clearCallingIdentity();
        try {
            switch (nome) {
                case "bateria": return "OK " + bateria(c);
                case "filme":
                    if ("desligar".equals(valor)) return Filme.desligar(c) ? "OK" : "RECUSADO";
                    if (!android.provider.Settings.System.canWrite(c)) return "SEM_PERMISSAO";
                    Filme.escolher(c, numero(valor, 10, 100));
                    return Filme.ligar(c, 1) ? "OK" : "RECUSADO";
                case "dormir": {
                    int minutos = numero(valor, 0, 180);
                    SharedPreferences p = c.getSharedPreferences(Acesso.PREF, 0);
                    p.edit().putInt("sono", minutos).apply(); Dormir.marcar(c, p, minutos); return "OK";
                }
                case "alerta":
                    if (sim(valor) && c.checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) return "SEM_PERMISSAO";
                    c.getSharedPreferences("bateria", 0).edit().putBoolean("aviso80", sim(valor)).apply(); return "OK";
                case "segurar":
                    c.getPackageManager().setComponentEnabledSetting(new ComponentName(c, "org.portalmcp.painel.AoAcordar"),
                        sim(valor) ? android.content.pm.PackageManager.COMPONENT_ENABLED_STATE_ENABLED : android.content.pm.PackageManager.COMPONENT_ENABLED_STATE_DISABLED,
                        android.content.pm.PackageManager.DONT_KILL_APP);
                    return "OK";
                case "idioma":
                    if (!java.util.Set.of("portal", "en", "pt-BR", "es", "fr", "de", "ja", "ko", "zh", "vi", "ru").contains(valor)) throw new IllegalArgumentException();
                    c.getSystemService(android.app.LocaleManager.class).setApplicationLocales(
                        "portal".equals(valor) ? LocaleList.getEmptyLocaleList() : LocaleList.forLanguageTags(valor));
                    return "OK";
                case "abrir": {
                    Class<?> tela;
                    switch (valor) {
                        case "som": tela = Som.class; break;
                        case "toque": tela = Toque.class; break;
                        case "vibracao": tela = Testar.class; break;
                        case "fora": tela = Fora.class; break;
                        case "bateria": tela = Carga.class; break;
                        // As abas do painel. Atividade fica de fora: o historico de pedidos e so do dono.
                        case "inicio": case "jogar": case "controle":
                            c.startActivity(new Intent(c, Painel.class).putExtra("aba", "inicio".equals(valor) ? 0 : "jogar".equals(valor) ? 1 : 2)
                                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP));
                            return "OK";
                        default: throw new IllegalArgumentException();
                    }
                    c.startActivity(new Intent(c, tela).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); return "OK";
                }
                default: throw new IllegalArgumentException();
            }
        } finally { Binder.restoreCallingIdentity(id); }
    }
    private static boolean sim(String v) {
        if (!"sim".equals(v) && !"nao".equals(v)) throw new IllegalArgumentException();
        return "sim".equals(v);
    }
    private static int numero(String v, int minimo, int maximo) {
        int n = Integer.parseInt(v);
        if (n < minimo || n > maximo) throw new IllegalArgumentException();
        return n;
    }
    /** Gasto por hora em espera; depois minutos atras:nivel:carregando:tela, do mais antigo ao mais novo. So numeros. */
    private static String bateria(Context c) {
        java.util.List<long[]> l = Registro.ler(c.getSharedPreferences("bateria", 0));
        long agora = System.currentTimeMillis() / 60_000;
        StringBuilder s = new StringBuilder(String.format(java.util.Locale.ROOT, "%.1f;", Registro.espera(l)));
        for (int i = 0; i < l.size(); i++) {
            long[] n = l.get(i);
            s.append(i == 0 ? "" : ",").append(agora - n[0]).append(':').append(n[1]).append(':').append(n[2]).append(':').append(n[3]);
        }
        return s.toString();
    }
    /** So existe na versao com o jogo dentro. As telas sao fixas: o PC escolhe uma, nao manda um nome. */
    private void abrirJogo(String tela) {
        if (Fora.jogoDentro(getContext()) == null || tela == null) throw new IllegalArgumentException();
        String classe;
        switch (tela) {
            case "consoles": classe = "com.metallic.chiaki.main.MainActivity"; break;
            case "ajustes": classe = "com.metallic.chiaki.settings.SettingsActivity"; break;
            case "jogar": classe = "com.metallic.chiaki.jogar.JogarActivity"; break;
            default: throw new IllegalArgumentException();
        }
        long id = Binder.clearCallingIdentity();
        try {
            getContext().startActivity(new Intent().setClassName(getContext(), classe).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        } finally { Binder.restoreCallingIdentity(id); }
    }
    public Cursor query(Uri u,String[] c,String s,String[] a,String o){throw new UnsupportedOperationException();}
    public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
    public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
    public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
    public String getType(Uri u){return null;}
}
