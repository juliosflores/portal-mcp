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
        linha(4,marcado(4),Fala.t("Um aparelho em casa faz a ponte","A device at home is the bridge"),Fala.t("Serve uma TV com Android, um celular velho ou um PC ligado em casa. Toque para ver como.","An Android TV, an old phone or a PC left on at home will do. Tap to see how."));
        if(prefs.getInt("ponte",0)==4)linha(5,marcado(5),Fala.t("PS5 adicionado pelo endereço 100.x","PS5 added by its 100.x address"),Fala.t("O ps5-tailscale mostra o endereço. Cadastre o PS5 antes, em casa, e digite esse endereço no app.","ps5-tailscale shows the address. Register the PS5 at home first and type that address in the app."));
        else linha(5,marcado(5),Fala.t("PS5 adicionado pelo IP de casa","PS5 added by its home IP"),Fala.t("Longe de casa o app não acha o PS5 sozinho. Cadastre antes, em casa, e digite o IP dele.","Away from home the app cannot find the PS5 by itself. Register it at home first and type its IP."));
        boolean[] ok={net,!jogo.isEmpty(),vpn,marcado(3),marcado(4),marcado(5)}; int primeiro=-1;
        for(int n=PASSOS-1;n>=0;n--)if(!ok[n])primeiro=n;
        chamada.setText(primeiro<0?Fala.t("Tudo marcado. Falta o teste.","All set. Only the test is left."):Fala.t("Parou no passo ","Stopped at step ")+(primeiro+1)); chamada.setTextColor(primeiro<0?0xff35d39a:Visual.AMBAR);
    }
    private boolean marcado(int n){return prefs.getBoolean("passo"+n,false);}
    /** Nem todo mundo tem um PC ligado em casa: cada aparelho tem o seu passo a passo. */
    private void ponte(){
        String[] nomes={Fala.t("TV com Android ou TV box","Android TV or TV box"),Fala.t("Celular Android velho","Old Android phone"),"Apple TV",Fala.t("PC ou mini PC","PC or mini PC"),Fala.t("Só o PS5, desbloqueado","Only the PS5, jailbroken")};
        String[] passos={Fala.t("Instale o Tailscale pela loja da TV e entre na sua conta. No app: sua foto, Settings, Subnet routing, Add route. Deixe a TV na tomada. TV Samsung e LG não têm app pronto.","Install Tailscale from the TV's store and sign in to your account. In the app: your picture, Settings, Subnet routing, Add route. Leave the TV plugged in. Samsung and LG TVs have no ready-made app."),
            Fala.t("Instale o Tailscale no celular e entre na sua conta. No app: sua foto, Settings, Subnet routing, Add route. Deixe no carregador e no Wi-Fi de casa.","Install Tailscale on the phone and sign in to your account. In the app: your picture, Settings, Subnet routing, Add route. Leave it on the charger and on your home Wi-Fi."),
            Fala.t("Instale o Tailscale na Apple TV e entre na sua conta. No app: Subnet Router, Advertise New Route. Deixe ela como central da casa, para não cair ao dormir.","Install Tailscale on the Apple TV and sign in to your account. In the app: Subnet Router, Advertise New Route. Set it as the home hub so it stays reachable while asleep."),
            Fala.t("Instale o Tailscale no PC e entre na sua conta. Depois rode: tailscale set --advertise-routes=192.168.1.0/24. O PC precisa ficar ligado.","Install Tailscale on the PC and sign in to your account. Then run: tailscale set --advertise-routes=192.168.1.0/24. The PC must stay on."),
            Fala.t("Só para PS5 desbloqueado. O projeto ps5-tailscale roda o Tailscale no próprio console. Use uma versão mais nova que a 0.7.6, que tem falha de segurança. O PS5 precisa estar ligado: de longe ele não acorda.","Only for a jailbroken PS5. The ps5-tailscale project runs Tailscale on the console itself. Use a version newer than 0.7.6, which has a security flaw. The PS5 must be on: it cannot be woken from far away.")};
        int[] desenhos={R.drawable.i_filme,R.drawable.i_toque,R.drawable.i_filme,R.drawable.i_pc,R.drawable.i_controle};
        android.app.Dialog j=new android.app.Dialog(this,android.R.style.Theme_Material_Dialog_NoActionBar);
        LinearLayout c=v.caixa(true); c.setPadding(v.dp(26),v.dp(18),v.dp(26),v.dp(20)); c.setBackground(v.forma(0xff10151f,Visual.BORDA,1,26));
        v.texto(c,Fala.t("O que fica ligado em casa?","What stays on at home?"),22,Visual.CLARO,false);
        Button[] b=new Button[nomes.length]; LinearLayout fila=null;
        TextView como=new TextView(this), rota=new TextView(this);
        java.util.function.IntConsumer ver=n -> {
            for(int i=0;i<b.length;i++)b[i].setBackground(v.tocavel(i==n?Visual.CARTAO_ATIVO:0x1affffff,16));
            como.setText(passos[n]); rota.setText(n==4?Fala.t("No passo 6, adicione o PS5 pelo endereço 100.x que o ps5-tailscale mostra.","In step 6, add the PS5 by its 100.x address, shown by ps5-tailscale."):Fala.t("A rota é a numeração da sua casa, como 192.168.1.0/24. Depois aprove em login.tailscale.com, em Machines.","The route is your home network, such as 192.168.1.0/24. Then approve it at login.tailscale.com, under Machines."));
            prefs.edit().putInt("ponte",n).apply();
        };
        for(int i=0;i<b.length;i++){
            final int n=i;
            if(i%2==0){fila=v.caixa(false); LinearLayout.LayoutParams lf=new LinearLayout.LayoutParams(-1,-2); lf.topMargin=v.dp(8); c.addView(fila,lf);}
            b[i]=v.botao(fila,0x1affffff,Visual.CLARO,46); b[i].setMaxLines(1); v.rotulo(b[i],desenhos[i],nomes[i]);
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-2,1); if(i%2==1)lp.leftMargin=v.dp(8); b[i].setLayoutParams(lp);
            b[i].setOnClickListener(x -> ver.accept(n));
        }
        como.setTextSize(16); como.setTextColor(Visual.CLARO); como.setPadding(0,v.dp(12),0,0); c.addView(como);
        rota.setTextSize(15); rota.setTextColor(Visual.CINZA); rota.setPadding(0,v.dp(6),0,0); c.addView(rota);
        LinearLayout f=v.caixa(false); f.setPadding(0,v.dp(12),0,0); c.addView(f);
        Button nao=v.botao(f,0x1affffff,Visual.CLARO,46), sim=v.botao(f,Visual.CLARO,Visual.FUNDO,46);
        nao.setLayoutParams(new LinearLayout.LayoutParams(0,-2,1)); LinearLayout.LayoutParams ls=new LinearLayout.LayoutParams(0,-2,1); ls.leftMargin=v.dp(8); sim.setLayoutParams(ls);
        nao.setText(Fala.t("Ainda não","Not ready yet")); v.rotulo(sim,R.drawable.i_certo,Fala.t("Já está pronto","It is ready"));
        nao.setOnClickListener(x -> {prefs.edit().putBoolean("passo4",false).apply(); j.dismiss(); conferir();});
        sim.setOnClickListener(x -> {prefs.edit().putBoolean("passo4",true).apply(); j.dismiss(); conferir();});
        int antes=Math.max(0,Math.min(b.length-1,prefs.getInt("ponte",0))); ver.accept(antes);
        ScrollView r=new ScrollView(this); r.addView(c); j.setContentView(r);
        j.getWindow().setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(0)); j.show(); j.getWindow().setLayout(v.dp(760),-2); b[antes].requestFocus();
    }
    private void tocar(int n){
        if(n==4){ponte(); return;}
        if(n>=MANUAL){prefs.edit().putBoolean("passo"+n,!marcado(n)).apply(); conferir(); return;}
        if(n==1&&jogoDentro(this)!=null){startActivity(jogoDentro(this)); return;}
        String app=n==1?(jogo.isEmpty()?"":jogo.substring(0,jogo.indexOf('\n'))):Painel.VPN;
        Intent i=n==0?new Intent(Settings.ACTION_WIFI_SETTINGS):app.isEmpty()?null:getPackageManager().getLaunchIntentForPackage(app);
        if(i==null){v.aviso(n==1?Fala.t("Não achei nenhum. O Chiaki é um deles.","None found. Chiaki is one of them."):Fala.t("O Tailscale não está instalado.","Tailscale is not installed.")); return;}
        try{startActivity(i);}catch(ActivityNotFoundException e){v.aviso(Fala.t("O Portal não tem essa tela.","This Portal does not have that screen."));}
    }
    @Override protected void onStart(){super.onStart(); relogio.post(ciclo);}
    @Override protected void onStop(){relogio.removeCallbacks(ciclo); super.onStop();}
}
