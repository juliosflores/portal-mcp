package org.portalmcp.painel;

import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.os.*;
import java.util.Map;

public final class Canal extends ContentProvider {
    static final String PREF = "painel";
    private static final Map<String,String> TIPOS = Map.of(
        "texto","Texto Unicode", "ler","Consulta", "tela","Controle da tela", "apps","Aplicativos",
        "arquivo","Transferência", "sistema","Sistema", "teste","Teste de conexão");

    public boolean onCreate() { return true; }

    // O serviço de atividades já está em execução. Evita iniciar o utilitário
    // content a cada consulta. Não aceita texto nem altera a permissão local.
    @Override public void dump(java.io.FileDescriptor fd, java.io.PrintWriter out, String[] args) {
        int uid = Binder.getCallingUid();
        // ActivityThread entrega o dump na thread principal com o UID do app.
        if (uid != android.os.Process.myUid() && uid != 1000 && uid != 2000) return;
        SharedPreferences p = getContext().getSharedPreferences(PREF, 0);
        boolean pausa = p.getBoolean("pausa", false);
        String tipo = "teste";
        if (args != null && args.length >= 2 && "portal".equals(args[args.length - 2])) {
            tipo = args[args.length - 1];
            if (!TIPOS.containsKey(tipo) || "texto".equals(tipo)) return;
        }
        if (!"teste".equals(tipo)) registrar(p, tipo, pausa);
        out.println("PORTAL_MCP_03 " + tipo + " " + (pausa ? "PAUSA" : "OK"));
    }

    private void registrar(SharedPreferences p, String metodo, boolean pausa) {
        p.edit().putLong("quando", System.currentTimeMillis())
            .putString("tipo", TIPOS.get(metodo)).putBoolean("recusado", pausa).apply();
    }

    @Override public Bundle call(String metodo, String arg, Bundle extras) {
        if (Binder.getCallingUid() != 2000 || !TIPOS.containsKey(metodo))
            throw new SecurityException("Pedido não autorizado");
        SharedPreferences p = getContext().getSharedPreferences(PREF, 0);
        if ("teste".equals(metodo)) {
            Bundle versao = new Bundle();
            versao.putString("portal", p.getBoolean("pausa", false) ? "PAUSA" : "OK_0.3.1");
            return versao;
        }
        boolean pausa = p.getBoolean("pausa", false);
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
        Bundle b = new Bundle();
        b.putString("portal", pausa ? "PAUSA" : "OK");
        return b;
    }
    public Cursor query(Uri u,String[] c,String s,String[] a,String o){throw new UnsupportedOperationException();}
    public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
    public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
    public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
    public String getType(Uri u){return null;}
}
