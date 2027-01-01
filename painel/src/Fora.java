package org.portalmcp.painel;

import android.app.Activity;
import android.content.*;
import android.content.pm.*;
import android.net.*;
import android.os.*;
import android.provider.Settings;
import android.view.*;
import android.widget.*;

/**
 * Jogar longe de casa, passo a passo: mostra onde parou. Tres passos o app confere sozinho; os outros tres ficam no PS5 e na
 * casa do dono, entao ele marca. O app nao tem internet, por isso nao testa o PS5: o teste final e dele.
 */
public final class Fora extends Activity {
    /** O nosso Chiaki, de outro repositorio (AGPL): gatilho duro e pacote que cabe no Tailscale. */
    static final String CHIAKI="org.portalmcp.chiaki";
    /** Na versao com o jogo dentro, esta tela existe no proprio app. Ela cuida do Tailscale e abre o PS5. */
    static Intent jogoDentro(Context c){
        Intent i=new Intent().setClassName(c.getPackageName(),"com.metallic.chiaki.jogar.JogarActivity");
        return i.resolveActivityInfo(c.getPackageManager(),0)==null?null:i;
    }
    private static final int PASSOS=6, MANUAL=3;
    private final Handler relogio=new Handler(Looper.getMainLooper());
    private final ImageView[] marcas=new ImageView[PASSOS]; private final TextView[] nomes=new TextView[PASSOS], detalhes=new TextView[PASSOS];
    private Visual v; private SharedPreferences prefs; private TextView chamada; private String jogo="";
    private final Runnable ciclo=new Runnable(){public void run(){conferir(); relogio.postDelayed(this,2000);}};

    @Override public void onCreate(Bundle b){
        super.onCreate(b); v=new Visual(this); prefs=getSharedPreferences("fora",0); LinearLayout p=v.pagina();
        LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); p.addView(topo);
        v.voltar(topo); v.icone(topo,R.drawable.i_sair_casa,Visual.CLARO,30);
        v.texto(topo,Fala.t("Jogar fora de casa","Play away from home"),26,Visual.CLARO,false).setPadding(v.dp(12),0,0,0);
        chamada=v.texto(topo,"",16,Visual.CINZA,false); chamada.setGravity(Gravity.END); chamada.setPadding(v.dp(20),0,v.dp(6),0);
        chamada.setLayoutParams(new LinearLayout.LayoutParams(0,-2,1));
        LinearLayout lista=v.caixa(true); LinearLayout.LayoutParams ll=new LinearLayout.LayoutParams(-1,0,1); ll.topMargin=v.dp(6); p.addView(lista,ll);
        for(int i=0;i<PASSOS;i++){
            final int n=i; LinearLayout q=v.caixa(false); q.setGravity(Gravity.CENTER_VERTICAL); q.setPadding(v.dp(18),v.dp(4),v.dp(18),v.dp(4)); q.setMinimumHeight(v.dp(58));
            q.setBackground(v.tocavel(0x1affffff,16)); v.destaque(q); q.setOnClickListener(x -> tocar(n));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,0,1); lp.topMargin=v.dp(8); lista.addView(q,lp);
            marcas[i]=v.icone(q,R.drawable.i_parar,Visual.CINZA,28);
            LinearLayout t=v.caixa(true); t.setPadding(v.dp(16),0,0,0); q.addView(t,new LinearLayout.LayoutParams(0,-2,1));
            nomes[i]=v.texto(t,"",18,Visual.CLARO,false); detalhes[i]=v.texto(t,"",14,Visual.CINZA,false);
        }
        TextView fim=v.texto(p,Fala.t("Teste antes de sair: ligue o Portal na internet do celular e abra o jogo.","Test before you leave: connect the Portal to your phone's hotspot and open the game."),16,Visual.CLARO,false);
        fim.getLayoutParams().width=-1; fim.setGravity(Gravity.CENTER); fim.setPadding(0,v.dp(12),0,v.dp(4));
    }
    private void linha(int n,boolean feito,String nome,String detalhe){
        boolean meu=n>=MANUAL;
        nomes[n].setText((n+1)+".  "+nome); detalhes[n].setText(detalhe);
        marcas[n].setImageResource(feito?R.drawable.i_certo:meu?R.drawable.i_parar:R.drawable.i_alerta);
        marcas[n].setColorFilter(feito?Visual.AZUL:meu?Visual.CINZA:Visual.AMBAR);
        ((View)marcas[n].getParent()).setContentDescription(nome+". "+(feito?Fala.t("Feito","Done"):Fala.t("Falta","To do"))+". "+detalhe);
    }
    /** O Chiaki Portal, se estiver instalado; senao, o app de jogo a distancia que aparecer no menu. Devolve pacote, quebra de linha e nome. */
    static String acharJogo(Context c){
        PackageManager pm=c.getPackageManager();
        if(jogoDentro(c)!=null)return c.getPackageName()+"\nPortal MCP";
        if(pm.getLaunchIntentForPackage(CHIAKI)!=null)return CHIAKI+"\nChiaki Portal";
        for(ResolveInfo r:pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER),0)){
            String nome=String.valueOf(r.loadLabel(pm)), limpo=nome.toLowerCase(java.util.Locale.ROOT);
            if(limpo.contains("chiaki")||limpo.contains("remote play")||limpo.contains("pxplay")||limpo.contains("psplay"))return r.activityInfo.packageName+"\n"+nome;
        }
        return "";
    }
    private void conferir(){
        ConnectivityManager cm=getSystemService(ConnectivityManager.class); boolean net=false, login=false, vpn=false;
        for(Network n:cm.getAllNetworks()){
            NetworkCapabilities c=cm.getNetworkCapabilities(n); if(c==null)continue;
            if(c.hasTransport(NetworkCapabilities.TRANSPORT_VPN)){vpn=true; continue;}
            net|=c.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED); login|=c.hasCapability(NetworkCapabilities.NET_CAPABILITY_CAPTIVE_PORTAL);
        }
        jogo=acharJogo(this); boolean tem=getPackageManager().getLaunchIntentForPackage(Painel.VPN)!=null;
        linha(0,net,Fala.t("Internet no Portal","Internet on the Portal"),net?Fala.t("Funcionando","Working"):login?Fala.t("Esta rede pede login. Toque e entre pela tela do Wi-Fi.","This network asks for a login. Tap and sign in from the Wi-Fi screen."):Fala.t("Sem internet. Toque para escolher o Wi-Fi.","No internet. Tap to choose a Wi-Fi network."));
        linha(1,!jogo.isEmpty(),Fala.t("App de Remote Play","Remote Play app"),jogo.isEmpty()?Fala.t("Não achei nenhum. O Chiaki é um deles.","None found. Chiaki is one of them."):jogo.substring(jogo.indexOf('\n')+1));
        linha(2,vpn,Fala.t("Tailscale ligado","Tailscale on"),vpn?Fala.t("Funcionando","Working"):tem?Fala.t("Toque para abrir o Tailscale e ligar.","Tap to open Tailscale and turn it on."):Fala.t("O Tailscale não está instalado.","Tailscale is not installed."));
        linha(3,marcado(3),Fala.t("PS5 pronto para acordar","PS5 ready to wake up"),Fala.t("No PS5: ligue o Remote Play e, na economia de energia, deixe o repouso conectado à internet e ligar pela rede.","On the PS5: turn on Remote Play and, under power saving, let rest mode stay online and be turned on from the network."));
        linha(4,marcado(4),Fala.t("Um aparelho em casa faz a ponte","A device at home is the bridge"),Fala.t("O PS5 não roda Tailscale. Um PC ou TV box ligado em casa precisa dividir a rede (subnet router).","The PS5 cannot run Tailscale. A PC or TV box left on at home must share the network (subnet router)."));
        linha(5,marcado(5),Fala.t("PS5 adicionado pelo IP de casa","PS5 added by its home IP"),Fala.t("Longe de casa o app não acha o PS5 sozinho. Cadastre antes, em casa, e digite o IP dele.","Away from home the app cannot find the PS5 by itself. Register it at home first and type its IP."));
        boolean[] ok={net,!jogo.isEmpty(),vpn,marcado(3),marcado(4),marcado(5)}; int primeiro=-1;
        for(int n=PASSOS-1;n>=0;n--)if(!ok[n])primeiro=n;
        chamada.setText(primeiro<0?Fala.t("Tudo marcado. Falta o teste.","All set. Only the test is left."):Fala.t("Parou no passo ","Stopped at step ")+(primeiro+1)); chamada.setTextColor(primeiro<0?0xff35d39a:Visual.AMBAR);
    }
    private boolean marcado(int n){return prefs.getBoolean("passo"+n,false);}
    private void tocar(int n){
        if(n>=MANUAL){prefs.edit().putBoolean("passo"+n,!marcado(n)).apply(); conferir(); return;}
        if(n==1&&jogoDentro(this)!=null){startActivity(jogoDentro(this)); return;}
        String app=n==1?(jogo.isEmpty()?"":jogo.substring(0,jogo.indexOf('\n'))):Painel.VPN;
        Intent i=n==0?new Intent(Settings.ACTION_WIFI_SETTINGS):app.isEmpty()?null:getPackageManager().getLaunchIntentForPackage(app);
        if(i==null)return;
        try{startActivity(i);}catch(ActivityNotFoundException e){v.aviso(Fala.t("O Portal não tem essa tela.","This Portal does not have that screen."));}
    }
    @Override protected void onStart(){super.onStart(); relogio.post(ciclo);}
    @Override protected void onStop(){relogio.removeCallbacks(ciclo); super.onStop();}
}
