package org.portalmcp.painel;

import android.app.Activity;
import android.content.*;
import android.content.pm.*;
import android.graphics.drawable.Drawable;
import android.media.AudioManager;
import android.net.*;
import android.net.wifi.*;
import android.os.*;
import android.provider.Settings;
import android.text.TextUtils;
import android.view.*;
import android.widget.*;
import java.text.SimpleDateFormat;
import java.util.*;

public final class Painel extends Activity {
    private static final int[] TEMPOS={1,5,15,30,60}, SONO={0,30,60,90};
    private static final String VPN="com.tailscale.ipn";
    private final Handler relogio=new Handler(Looper.getMainLooper());
    private final Runnable ciclo=new Runnable(){public void run(){atualizar();relogio.postDelayed(this,3000);}};
    private final SharedPreferences.OnSharedPreferenceChangeListener mudou=(p,k) -> atualizar();
    private static final String[] ABAS={"Início","Jogar","Controle","Atividade"};
    private static final int[] DESENHOS={R.drawable.i_casa,R.drawable.i_jogar,R.drawable.i_controle,R.drawable.i_atividade};
    // Nome, brilho em %, minutos de tela. Um modo so junta ajustes que o dono ja podia fazer um por um.
    private static final Object[][] MODOS={{"Jogar",100,30,R.drawable.i_jogar},{"Filme",60,60,R.drawable.i_filme},{"Economizar",30,1,R.drawable.i_folha}};
    private final java.util.concurrent.ExecutorService fundo=java.util.concurrent.Executors.newSingleThreadExecutor();
    private Visual v;
    private SharedPreferences prefs;
    private AudioManager audio;
    private final LinearLayout[] paginas=new LinearLayout[4];
    private final TextView[] abas=new TextView[4];
    private final Bloco[] modos=new Bloco[3];
    private final ImageView[] marcas=new ImageView[6];
    private final TextView[] itens=new TextView[6];
    private int aba;
    private TextView hora, chamada, motivo, estado, explica, resumo;
    private Button pausar, prazo, detalhes;
    private LinearLayout pedidos, apps;
    private Bloco tela, vpn, wifi, sono, acesso;
    private Medidor anel;
    private Grafico grafico;
    private SeekBar brilho, volume;
    private TextView vBrilho, vVolume;
    private boolean vpnMudando;
    private volatile String hub="";
    private long botao;
    // O toque vale pelo que esta escrito no botao: o prazo pode vencer entre o desenho e o dedo.
    private boolean viuPausa, viuPrazo;

    /** Um quadro da grade: icone, titulo, valor grande e detalhe. */
    private final class Bloco {
        final LinearLayout raiz; final ImageView icone; final TextView valor, detalhe; final String nome;
        Bloco(LinearLayout pai,int id,String nome,View.OnClickListener acao){
            this.nome=nome;
            raiz=v.caixa(true); raiz.setPadding(v.dp(18),v.dp(10),v.dp(14),v.dp(10)); raiz.setMinimumHeight(v.dp(88));
            raiz.setGravity(Gravity.CENTER_VERTICAL);
            v.destaque(raiz); raiz.setOnClickListener(acao);
            LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); raiz.addView(topo);
            icone=v.icone(topo,id,Visual.CLARO,28);
            TextView t=v.texto(topo,nome,15,Visual.CINZA,false); t.setPadding(v.dp(10),0,0,0);
            valor=v.texto(raiz,"",22,Visual.CLARO,false); valor.setMaxLines(1); valor.setEllipsize(TextUtils.TruncateAt.END);
            valor.setPadding(0,v.dp(4),0,0);
            detalhe=v.texto(raiz,"",14,Visual.CINZA,false); detalhe.setMaxLines(1); detalhe.setEllipsize(TextUtils.TruncateAt.END);
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,1);
            lp.setMargins(v.dp(6),v.dp(6),v.dp(6),v.dp(6)); pai.addView(raiz,lp);
        }
        /** Icone ao lado do texto, para as faixas baixas. */
        void deitar(){
            LinearLayout topo=(LinearLayout)raiz.getChildAt(0); topo.removeViewAt(1); raiz.removeAllViews(); topo.removeAllViews();
            raiz.setOrientation(LinearLayout.HORIZONTAL); raiz.setMinimumHeight(v.dp(62)); raiz.addView(icone,new LinearLayout.LayoutParams(v.dp(34),v.dp(34)));
            LinearLayout t=v.caixa(true); t.setPadding(v.dp(16),0,0,0); valor.setPadding(0,0,0,0); t.addView(valor); t.addView(detalhe); raiz.addView(t);
        }
        Boolean antes;
        void mostrar(String a,String b,boolean ativo){
            valor.setText(a); detalhe.setText(b);
            raiz.setContentDescription(nome+": "+a+". "+b);
            // Trocar o fundo a cada ciclo apagaria o efeito do toque.
            if(antes==null||antes!=ativo)raiz.setBackground(v.tocavel(ativo?Visual.CARTAO_ATIVO:Visual.CARTAO,22));
            antes=ativo;
        }
    }

    @Override public void onCreate(Bundle salvo){
        super.onCreate(salvo);
        v=new Visual(this); prefs=getSharedPreferences(Acesso.PREF,0); audio=getSystemService(AudioManager.class);
        LinearLayout raiz=v.pagina();
        topo(raiz);
        FrameLayout palco=new FrameLayout(this); raiz.addView(palco,new LinearLayout.LayoutParams(-1,0,1));
        for(int n=0;n<4;n++){paginas[n]=v.caixa(true); palco.addView(paginas[n],new FrameLayout.LayoutParams(-1,-1));}
        inicio(paginas[0]); jogar(paginas[1]); atividade(paginas[3]);
        ir(salvo==null?0:salvo.getInt("aba",0));
        fundo.execute(this::listarApps);
        Registro.ligar(this);
    }
    @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putInt("aba",aba);}
    @Override protected void onDestroy(){fundo.shutdownNow();super.onDestroy();}
    /** L1 e R1 trocam de aba, como nos menus de console. */
    private void tocou(){boolean novo=botao==0; botao=android.os.SystemClock.elapsedRealtime(); if(novo)atualizar();}
    // So para o desenho: o evento segue normal e continua movendo o foco.
    @Override public boolean dispatchGenericMotionEvent(MotionEvent e){
        if(anel!=null&&e.isFromSource(InputDevice.SOURCE_JOYSTICK)&&e.getActionMasked()==MotionEvent.ACTION_MOVE){
            anel.ler(e); float h=e.getAxisValue(MotionEvent.AXIS_HAT_X),v=e.getAxisValue(MotionEvent.AXIS_HAT_Y);
            lado(h<-.5f,KeyEvent.KEYCODE_DPAD_LEFT); lado(h>.5f,KeyEvent.KEYCODE_DPAD_RIGHT); lado(v<-.5f,KeyEvent.KEYCODE_DPAD_UP); lado(v>.5f,KeyEvent.KEYCODE_DPAD_DOWN);
            if(Math.abs(anel.x)+Math.abs(anel.y)+Math.abs(anel.z)+Math.abs(anel.rz)+Math.abs(h)+Math.abs(v)>.5f)tocou();
        }
        return super.dispatchGenericMotionEvent(e);
    }
    private void lado(boolean sim,int k){if(sim)anel.apertar(k); else anel.soltar(k);}
    @Override public boolean dispatchKeyEvent(KeyEvent e){
        int k=e.getKeyCode();
        if(anel!=null&&(KeyEvent.isGamepadButton(k)||e.isFromSource(InputDevice.SOURCE_GAMEPAD))){
            if(e.getAction()==KeyEvent.ACTION_DOWN){anel.apertar(k); tocou();} else anel.soltar(k);
        }
        if(k!=KeyEvent.KEYCODE_BUTTON_L1&&k!=KeyEvent.KEYCODE_BUTTON_R1)return super.dispatchKeyEvent(e);
        if(e.getAction()==KeyEvent.ACTION_DOWN&&e.getRepeatCount()==0){
            int passo=k==KeyEvent.KEYCODE_BUTTON_R1?1:3, n=(aba+passo)%4;
            if(n==2)n=(n+passo)%4; // Controle abre outra tela: so pelo toque ou pelo foco
            ir(n);
        }
        return true;
    }
    private void ir(int n){
        if(n==2){ // o teste usa a tela inteira e todos os botoes; fica fora das abas
            abrir(new Intent(this,Treino.class)); if(aba==2)aba=0; n=aba;
        }
        aba=n;
        for(int i=0;i<4;i++){
            paginas[i].setVisibility(i==n?View.VISIBLE:View.GONE);
            abas[i].setTextColor(i==n?Visual.CLARO:Visual.CINZA); abas[i].setSelected(i==n);
            abas[i].setBackground(v.tocavel(i==n?0x33ffffff:0,20));
            abas[i].getCompoundDrawablesRelative()[0].setTint(i==n?Visual.CLARO:Visual.CINZA);
        }
        abas[n].requestFocus(); // a pagina que tinha o foco pode ter sumido
    }
    private void topo(LinearLayout raiz){
        LinearLayout t=v.caixa(false); t.setGravity(Gravity.CENTER_VERTICAL); t.setPadding(v.dp(6),0,v.dp(6),v.dp(8)); raiz.addView(t);
        ImageView marca=new ImageView(this); marca.setImageDrawable(getApplicationInfo().loadIcon(getPackageManager()));
        marca.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        t.addView(marca,new LinearLayout.LayoutParams(v.dp(40),v.dp(40)));
        TextView nome=v.texto(t,"Portal MCP",20,Visual.CLARO,true); nome.setPadding(v.dp(12),0,v.dp(20),0);
        tecla(t,"L1");
        for(int i=0;i<4;i++){
            final int n=i; TextView a=v.texto(t,ABAS[i],16,Visual.CINZA,false); abas[i]=a;
            a.setGravity(Gravity.CENTER_VERTICAL); a.setMinHeight(v.dp(42)); a.setPadding(v.dp(14),0,v.dp(16),0);
            Drawable d=getDrawable(DESENHOS[i]).mutate(); d.setBounds(0,0,v.dp(22),v.dp(22));
            a.setCompoundDrawablesRelative(d,null,null,null); a.setCompoundDrawablePadding(v.dp(8));
            v.destaque(a); a.setOnClickListener(x -> ir(n));
        }
        tecla(t,"R1");
        t.addView(new Space(this),new LinearLayout.LayoutParams(0,1,1));
        hora=v.texto(t,"",22,Visual.CLARO,false);
    }
    private void tecla(LinearLayout t,String s){
        TextView k=v.texto(t,s,12,Visual.CINZA,true); k.setBackground(v.forma(0,0x66ffffff,1,6)); k.setPadding(v.dp(7),v.dp(2),v.dp(7),v.dp(2));
        ((LinearLayout.LayoutParams)k.getLayoutParams()).setMargins(v.dp(6),0,v.dp(6),0);
    }
    private LinearLayout cartao(LinearLayout pai,float peso){
        LinearLayout c=v.caixa(true); c.setBackground(v.cartao()); c.setPadding(v.dp(24),v.dp(16),v.dp(24),v.dp(14));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,peso);
        lp.setMargins(v.dp(6),v.dp(6),v.dp(6),v.dp(6)); pai.addView(c,lp); return c;
    }

    private void inicio(LinearLayout p){
        LinearLayout cima=v.caixa(false); p.addView(cima,new LinearLayout.LayoutParams(-1,0,1));
        LinearLayout heroi=cartao(cima,1.75f); heroi.setOrientation(LinearLayout.HORIZONTAL); heroi.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout fala=v.caixa(true); heroi.addView(fala,new LinearLayout.LayoutParams(0,-2,1));
        chamada=v.texto(fala,"",30,Visual.CLARO,false);
        motivo=v.texto(fala,"",16,Visual.CINZA,false); motivo.setMaxLines(2); motivo.setPadding(0,v.dp(4),v.dp(8),v.dp(4));
        detalhes=v.botao(fala,Visual.CLARO,Visual.FUNDO,46); detalhes.setText("Ver a checagem"); detalhes.setPadding(v.dp(24),0,v.dp(24),0);
        detalhes.getLayoutParams().width=-2; detalhes.setOnClickListener(x -> ir(1));
        anel=new Medidor(this); heroi.addView(anel,new LinearLayout.LayoutParams(v.dp(316),v.dp(157)));
        LinearLayout lado=v.caixa(true); cima.addView(lado,new LinearLayout.LayoutParams(0,-1,1));
        for(int i=0;i<3;i++){
            final int n=i; LinearLayout l=v.caixa(false); lado.addView(l,new LinearLayout.LayoutParams(-1,0,1));
            modos[i]=new Bloco(l,(Integer)MODOS[i][3],"Modo",x -> usarModo(n)); modos[i].deitar();
        }
        LinearLayout meio=v.caixa(false); p.addView(meio,new LinearLayout.LayoutParams(-1,-2));
        wifi=new Bloco(meio,R.drawable.i_wifi,"Wi-Fi",x -> abrir(new Intent(Settings.ACTION_WIFI_SETTINGS)));
        vpn=new Bloco(meio,R.drawable.i_rede,"Tailscale",x -> mudarVpn());
        vpn.raiz.setOnLongClickListener(x -> {abrirApp(VPN);return true;});
        sono=new Bloco(meio,R.drawable.i_lua,"Hora de dormir",x -> mudarSono());
        acesso=new Bloco(meio,R.drawable.i_pc,"Acesso do PC",x -> ir(3));
        HorizontalScrollView rolar=new HorizontalScrollView(this); rolar.setHorizontalScrollBarEnabled(false); rolar.setClipToPadding(false);
        apps=v.caixa(false); rolar.addView(apps); p.addView(rolar,new LinearLayout.LayoutParams(-1,-2));
        atalho("Depuração",getDrawable(R.drawable.i_pc),new Intent(Settings.ACTION_APPLICATION_DEVELOPMENT_SETTINGS),true);
    }
    private void jogar(LinearLayout p){
        LinearLayout l=v.caixa(false); p.addView(l,new LinearLayout.LayoutParams(-1,0,1));
        LinearLayout c=cartao(l,1.1f);
        v.texto(c,"Antes de jogar",22,Visual.CLARO,false);
        for(int i=0;i<6;i++){
            LinearLayout q=v.caixa(false); q.setGravity(Gravity.CENTER_VERTICAL); c.addView(q,new LinearLayout.LayoutParams(-1,0,1));
            q.setMinimumHeight(v.dp(44)); marcas[i]=v.icone(q,R.drawable.i_certo,Visual.AZUL,28);
            itens[i]=v.texto(q,"",16,Visual.CLARO,false); itens[i].setPadding(v.dp(14),0,0,0);
        }
        LinearLayout d=v.caixa(true); l.addView(d,new LinearLayout.LayoutParams(0,-1,1));
        controles(d);
        LinearLayout t=v.caixa(false); d.addView(t,new LinearLayout.LayoutParams(-1,0,1));
        tela=new Bloco(t,R.drawable.i_tela,"Tela apaga em",x -> mudarTela());
        new Bloco(t,R.drawable.i_controle,"Controle",x -> ir(2)).mostrar("Testar","Botões e analógicos",false);
        LinearLayout u=v.caixa(false); d.addView(u,new LinearLayout.LayoutParams(-1,0,1));
        new Bloco(u,R.drawable.i_bateria,"Bateria",x -> abrir(new Intent(Intent.ACTION_POWER_USAGE_SUMMARY))).mostrar("Gasto por app","Abre a tela do Android",false);
        new Bloco(u,R.drawable.i_espaco,"Espaço",x -> abrir(new Intent(Settings.ACTION_INTERNAL_STORAGE_SETTINGS))).mostrar("Liberar","Abre a tela do Android",false);
    }
    private void atividade(LinearLayout p){
        LinearLayout l=v.caixa(false); p.addView(l,new LinearLayout.LayoutParams(-1,0,1));
        LinearLayout c=cartao(l,1);
        v.texto(c,"Acesso do PC",15,Visual.CINZA,false);
        estado=v.texto(c,"",30,Visual.CLARO,false);
        explica=v.texto(c,"",15,Visual.CINZA,false);
        pausar=v.botao(c,Visual.CLARO,Visual.FUNDO,50);
        pausar.setOnClickListener(x -> gravar(!viuPausa,0));
        prazo=v.botao(c,0x1affffff,Visual.CLARO,44);
        prazo.setOnClickListener(x -> {
            if(viuPrazo&&Acesso.pausado(prefs))atualizar(); // venceu agora: mostra a pausa, nao libera
            else gravar(false,viuPrazo?0:System.currentTimeMillis()+3_600_000L);
        });
        TextView h=v.texto(c,"Últimos pedidos",15,Visual.CINZA,false); h.setPadding(0,v.dp(14),0,v.dp(4));
        pedidos=v.caixa(true); c.addView(pedidos);
        LinearLayout g=cartao(l,1.5f);
        v.texto(g,"Bateria nas últimas 24 horas",15,Visual.CINZA,false);
        grafico=new Grafico(this); LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,0,1); lp.topMargin=v.dp(12);
        grafico.setMinimumHeight(v.dp(180)); g.addView(grafico,lp);
        resumo=v.texto(g,"",15,Visual.CINZA,false); resumo.setPadding(0,v.dp(12),0,0);
    }
    private void usarModo(int n){
        if(!podeAjustar())return;
        boolean certo=Settings.System.putInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS_MODE,0)
            &Settings.System.putInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS,(Integer)MODOS[n][1]*255/100)
            &Settings.System.putInt(getContentResolver(),Settings.System.SCREEN_OFF_TIMEOUT,(Integer)MODOS[n][2]*60_000);
        v.aviso(certo?"Modo "+MODOS[n][0]+" ligado":"O Android recusou parte da mudança."); atualizar();
    }
    private void gravar(boolean pausa,long ate){
        if(!Acesso.mudar(prefs,pausa,ate))v.aviso("Falha ao salvar. Confira antes de sair.");
        atualizar();
    }
    private void controles(LinearLayout pai){
        LinearLayout l=v.caixa(true); pai.addView(l,new LinearLayout.LayoutParams(-1,-2));
        vBrilho=new TextView(this); vVolume=new TextView(this);
        brilho=barra(l,R.drawable.i_brilho,"Brilho",vBrilho,255);
        volume=barra(l,R.drawable.i_volume,"Volume",vVolume,audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC));
        brilho.setMin(5);
        brilho.setOnSeekBarChangeListener(new Mover(){void mudar(int n){
            if(!podeAjustar())return;
            Settings.System.putInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS_MODE,0);
            Settings.System.putInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS,n);
            vBrilho.setText(n*100/255+"%");
        }});
        volume.setOnSeekBarChangeListener(new Mover(){
            void mudar(int n){audio.setStreamVolume(AudioManager.STREAM_MUSIC,n,0); vVolume.setText(n*100/volume.getMax()+"%");}
            @Override public void onStopTrackingTouch(SeekBar s){
                if(audio.getStreamVolume(AudioManager.STREAM_MUSIC)!=s.getProgress())v.aviso("O volume deste Portal só muda nos botões.");
                super.onStopTrackingTouch(s);
            }
        });
    }
    private abstract class Mover implements SeekBar.OnSeekBarChangeListener {
        abstract void mudar(int n);
        public void onProgressChanged(SeekBar s,int n,boolean dono){if(dono)mudar(n);}
        public void onStartTrackingTouch(SeekBar s){}
        public void onStopTrackingTouch(SeekBar s){atualizar();}
    }
    private SeekBar barra(LinearLayout pai,int id,String nome,TextView valor,int max){
        LinearLayout c=v.caixa(false); c.setGravity(Gravity.CENTER_VERTICAL); c.setBackground(v.cartao());
        c.setPadding(v.dp(18),v.dp(8),v.dp(16),v.dp(8)); c.setMinimumHeight(v.dp(58));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);
        lp.setMargins(v.dp(6),v.dp(6),v.dp(6),v.dp(6)); pai.addView(c,lp);
        v.icone(c,id,Visual.CLARO,26);
        SeekBar s=new SeekBar(this); s.setMax(max); s.setContentDescription(nome);
        s.setProgressTintList(android.content.res.ColorStateList.valueOf(Visual.AZUL));
        s.setThumbTintList(android.content.res.ColorStateList.valueOf(Visual.CLARO));
        c.addView(s,new LinearLayout.LayoutParams(0,v.dp(44),1));
        valor.setTextSize(15); valor.setTextColor(Visual.CLARO); valor.setGravity(Gravity.END); valor.setMinWidth(v.dp(46));
        c.addView(valor); return s;
    }

    private void listarApps(){
        PackageManager pm=getPackageManager();
        List<ResolveInfo> achados=pm.queryIntentActivities(
            new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER),PackageManager.ResolveInfoFlags.of(0));
        achados.removeIf(r -> r.activityInfo.packageName.equals(getPackageName())
            || (r.activityInfo.applicationInfo.flags&ApplicationInfo.FLAG_SYSTEM)!=0);
        achados.sort(new ResolveInfo.DisplayNameComparator(pm));
        for(ResolveInfo r:achados){
            Intent i=pm.getLaunchIntentForPackage(r.activityInfo.packageName);
            if(i==null)continue;
            String nome=r.loadLabel(pm).toString(); Drawable d=r.loadIcon(pm);
            runOnUiThread(() -> {if(!isDestroyed())atalho(nome,d,i,false);});
        }
    }
    private void atalho(String nome,Drawable d,Intent i,boolean desenho){
        LinearLayout a=v.caixa(true); a.setGravity(Gravity.CENTER); a.setPadding(v.dp(6),v.dp(10),v.dp(6),v.dp(8));
        a.setBackground(v.tocavel(Visual.CARTAO,18)); v.destaque(a); a.setOnClickListener(x -> abrir(i)); a.setContentDescription(nome);
        ImageView im=new ImageView(this); im.setImageDrawable(d); if(desenho)im.setColorFilter(Visual.CLARO);
        im.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        a.addView(im,new LinearLayout.LayoutParams(v.dp(44),v.dp(44)));
        TextView t=v.texto(a,nome,13,Visual.CLARO,false); t.setPadding(0,v.dp(6),0,0); t.setMaxLines(1); t.setEllipsize(TextUtils.TruncateAt.END);
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(v.dp(112),-2);
        lp.setMargins(v.dp(6),v.dp(6),v.dp(6),v.dp(6)); apps.addView(a,lp);
    }
    private void abrir(Intent i){
        try{startActivity(i);}catch(ActivityNotFoundException|SecurityException e){v.aviso("O Portal não tem essa tela.");}
    }
    private void abrirApp(String pacote){
        Intent i=getPackageManager().getLaunchIntentForPackage(pacote);
        if(i==null)v.aviso("O Tailscale não está instalado."); else abrir(i);
    }

    private boolean podeAjustar(){
        if(Settings.System.canWrite(this))return true;
        v.aviso("Permita uma vez e volte para cá.");
        abrir(new Intent(Settings.ACTION_MANAGE_WRITE_SETTINGS,Uri.parse("package:"+getPackageName())));
        return false;
    }
    private int minutosTela(){
        return Math.max(1,Settings.System.getInt(getContentResolver(),Settings.System.SCREEN_OFF_TIMEOUT,60_000)/60_000);
    }
    private static int proximo(int[] lista,int atual){
        for(int n:lista)if(n>atual)return n;
        return lista[0];
    }
    private void mudarTela(){
        if(!podeAjustar())return;
        if(!Settings.System.putInt(getContentResolver(),Settings.System.SCREEN_OFF_TIMEOUT,proximo(TEMPOS,minutosTela())*60_000))
            v.aviso("O Android recusou a mudança.");
        atualizar();
    }
    private void mudarSono(){
        int atual=Dormir.quando(this,prefs)==0?0:prefs.getInt("sono",0), novo=proximo(SONO,atual);
        prefs.edit().putInt("sono",novo).apply(); Dormir.marcar(this,prefs,novo); atualizar();
    }
    private boolean vpnLigada(){
        ConnectivityManager cm=getSystemService(ConnectivityManager.class);
        for(Network n:cm.getAllNetworks()){
            NetworkCapabilities c=cm.getNetworkCapabilities(n);
            if(c!=null&&c.hasTransport(NetworkCapabilities.TRANSPORT_VPN))return true;
        }
        return false;
    }
    // O Tailscale oferece estes dois comandos para outros apps. Entrar na conta continua sendo nele.
    private void mudarVpn(){
        if(vpnMudando)return;
        boolean ligar=!vpnLigada();
        if(getPackageManager().getLaunchIntentForPackage(VPN)==null){v.aviso("O Tailscale não está instalado.");return;}
        sendBroadcast(new Intent(VPN+(ligar?".CONNECT_VPN":".DISCONNECT_VPN")).setClassName(VPN,VPN+".IPNReceiver"));
        vpnMudando=true; vpn.mostrar(ligar?"Ligando…":"Desligando…","Aguarde",ligar);
        relogio.postDelayed(() -> {
            vpnMudando=false;
            if(isDestroyed())return;
            atualizar();
            // Com o app parado o comando nao chega: abre o Tailscale, que liga sozinho.
            if(vpnLigada()!=ligar){v.aviso("Abrindo o Tailscale para concluir.");abrirApp(VPN);}
        },7000);
    }

    @Override public void onStart(){super.onStart();prefs.registerOnSharedPreferenceChangeListener(mudou);relogio.post(ciclo);}
    @Override public void onStop(){
        anel.soltarTudo(); relogio.removeCallbacks(ciclo); prefs.unregisterOnSharedPreferenceChangeListener(mudou); super.onStop();
    }
    private static String hora(long t){return new SimpleDateFormat("HH:mm",Locale.ROOT).format(new Date(t));}
    private static String duracao(long min){return min<60?min+" min":min/60+" h "+(min%60<10?"0":"")+min%60;}
    private static String gb(double bytes){return String.format(Locale.GERMANY,"%.1f GB",bytes/1e9);}

    private void atualizar(){
        boolean pausa=Acesso.pausado(prefs); long ate=prefs.getLong("ate",0); int cor=pausa?Visual.AMBAR:Visual.CLARO;
        viuPausa=pausa; viuPrazo=!pausa&&ate>0;
        if(!estado.getText().toString().equals(pausa?"Pausado":"Permitido"))pausar.setBackground(v.tocavel(cor,16));
        estado.setText(pausa?"Pausado":"Permitido"); estado.setTextColor(pausa?Visual.AMBAR:Visual.CLARO);
        explica.setText(pausa?"O PC não faz novos pedidos.":ate>0?"Pausa sozinho às "+hora(ate)+".":"Instalar e reiniciar pedem confirmação no PC.");
        pausar.setText(pausa?"Liberar acesso":"Pausar acesso");
        prazo.setText(pausa?"Liberar só por 1 hora":ate>0?"Tirar o limite de tempo":"Pausar sozinho em 1 hora");
        acesso.mostrar(pausa?"Pausado":"Permitido",pausa?"O PC não faz pedidos":ate>0?"Até "+hora(ate):"Toque para ver os pedidos",!pausa);
        hora.setText(hora(System.currentTimeMillis()));
        listarPedidos();
        int min=minutosTela(); tela.mostrar(duracao(min),"Toque para mudar",min>=30);
        if(!vpnMudando){boolean on=vpnLigada(); vpn.mostrar(on?"Ligado":"Desligado",on?"Funciona fora de casa":"Segure para abrir o app",on);}
        long d=Dormir.quando(this,prefs);
        sono.mostrar(d==0?"Desligada":"Pausa às "+hora(d),d==0?"Pausa o vídeo sozinho":"Toque para mais tempo",d>0);
        int b=Settings.System.getInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS,128);
        if(!brilho.isPressed()){brilho.setProgress(b); vBrilho.setText(b*100/255+"%");}
        for(int i=0;i<3;i++){
            int q=(Integer)MODOS[i][1], m=(Integer)MODOS[i][2];
            modos[i].mostrar((String)MODOS[i][0],"Brilho "+q+"%, tela "+duracao(m),b==q*255/100&&min==m);
        }
        if(!volume.isPressed()){
            int n=audio.getStreamVolume(AudioManager.STREAM_MUSIC); volume.setProgress(n); vVolume.setText(n*100/volume.getMax()+"%");
        }
        android.app.ActivityManager.MemoryInfo m=new android.app.ActivityManager.MemoryInfo();
        getSystemService(android.app.ActivityManager.class).getMemoryInfo(m);
        long livre=getFilesDir().getUsableSpace();
        resumo.setText("Memória livre "+gb(m.availMem)+"     Espaço livre "+gb(livre));
        grafico.mostrar(Registro.ler(getSharedPreferences("bateria",0)));
        checar(min,livre);
        try{fundo.execute(this::lerHub);}catch(java.util.concurrent.RejectedExecutionException e){/* fechando a tela */}
    }
    /** O modo do USB Hub diz se os controles estao vivos. Se o Android esconder, fica "nao sei" e nao "tudo certo". */
    private void lerHub(){
        try(java.io.BufferedReader r=new java.io.BufferedReader(new java.io.InputStreamReader(
                new ProcessBuilder("getprop","sys.qhen.usb_device_mode").start().getInputStream()))){
            String s=r.readLine(); hub=s==null?"":s.trim();
        }catch(java.io.IOException e){hub="";}
    }
    private void checar(int min,long livre){
        int faltas=0; String primeira="";
        String[] ruim=new String[6], bom=new String[6];
        // Nesta tela o PC nunca manda botao: se chegou um, foi da mao do dono.
        boolean usou=botao!=0&&android.os.SystemClock.elapsedRealtime()-botao<600_000L, naoSei=!usou&&!hub.equals("0")&&!hub.equals("1");
        ruim[0]=!usou&&hub.equals("1")?"Controles parados. Toque em USB Hub até DualSense":null; bom[0]=naoSei?"Controles: aperte um botão para testar":usou?"Controles respondendo":"Controles ligados";
        Intent i=registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        int nivel=i==null?0:i.getIntExtra("level",0)*100/Math.max(1,i.getIntExtra("scale",100)), calor=i==null?0:i.getIntExtra("temperature",0)/10;
        boolean fonte=i!=null&&i.getIntExtra("plugged",0)!=0;
        anel.mostrar(nivel,fonte);
        ruim[1]=nivel<20&&!fonte?"Bateria em "+nivel+"%, sem carregar":null; bom[1]="Bateria em "+nivel+"%"+restante(i,nivel,fonte);
        ruim[2]=calor>=45?"Bateria quente: "+calor+" °C":null; bom[2]="Temperatura boa: "+calor+" °C";
        ruim[3]=lerWifi(); bom[3]="Wi-Fi bom para streaming";
        ruim[4]=livre<1_000_000_000L?"Pouco espaço: "+gb(livre)+" livres":null; bom[4]=gb(livre)+" livres";
        ruim[5]=min<5?"A tela apaga em "+duracao(min):null; bom[5]="A tela apaga só depois de "+duracao(min);
        for(int n=0;n<6;n++){
            boolean mal=ruim[n]!=null, duvida=n==0&&naoSei;
            itens[n].setText(mal?ruim[n]:bom[n]); marcas[n].setImageResource(mal||duvida?R.drawable.i_alerta:R.drawable.i_certo);
            marcas[n].setColorFilter(mal?Visual.AMBAR:duvida?Visual.CINZA:Visual.AZUL);
            if(mal){faltas++; if(primeira.isEmpty())primeira=ruim[n];}
        }
        chamada.setText(faltas==0?"Pronto para jogar":faltas==1?"Falta 1 coisa":"Faltam "+faltas+" coisas");
        motivo.setText(faltas==0?(naoSei?"Bateria e Wi-Fi em ordem. Aperte L1 ou R1 para testar os controles.":"Controles, bateria e Wi-Fi em ordem."):primeira);
    }
    private void listarPedidos(){
        pedidos.removeAllViews();
        List<String[]> h=Acesso.historico(prefs);
        if(h.isEmpty())v.texto(pedidos,"Nenhum ainda",15,Visual.CLARO,false);
        for(String[] l:h.subList(0,Math.min(5,h.size()))){
            TextView t=v.texto(pedidos,hora(Long.parseLong(l[0]))+"   "+l[1]+(l[3].equals("1")?"":"  ×"+l[3])+(l[2].equals("1")?"  bloqueado":""),
                16,l[2].equals("1")?Visual.AMBAR:Visual.CLARO,false);
            t.setMaxLines(1); t.setPadding(0,v.dp(2),0,v.dp(2));
        }
    }
    private String restante(Intent i,int nivel,boolean fonte){
        if(i==null)return "";
        BatteryManager b=getSystemService(BatteryManager.class);
        if(fonte){
            long ms=b.computeChargeTimeRemaining();
            return nivel>=100?", cheia":ms>0?", cheia em "+duracao(ms/60_000):", carregando";
        }
        // Estimativa pelo consumo deste instante; some quando o sensor nao informa.
        long carga=b.getLongProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER), uso=Math.abs(b.getLongProperty(BatteryManager.BATTERY_PROPERTY_CURRENT_NOW));
        return carga>0&&uso>50_000&&uso<10_000_000?", cerca de "+duracao(carga*60/uso):"";
    }
    /** Mostra o quadro do Wi-Fi e devolve o problema para jogar, ou null. */
    @SuppressWarnings("deprecation") private String lerWifi(){
        WifiInfo w=getSystemService(WifiManager.class).getConnectionInfo();
        int s=w==null?-127:w.getRssi();
        if(s<=-127||w.getLinkSpeed()<=0){wifi.mostrar("Sem Wi-Fi","Toque para conectar",false);return "Sem Wi-Fi";}
        boolean rapido=w.getFrequency()>=4900;
        wifi.mostrar(s>=-60?"Ótimo":s>=-70?"Bom":"Fraco",(rapido?"5 GHz":"2,4 GHz")+"  ·  "+w.getLinkSpeed()+" Mbps",s>=-60);
        return s<-70?"Wi-Fi fraco. Chegue mais perto do roteador":rapido?null:"Wi-Fi em 2,4 GHz. O de 5 GHz engasga menos";
    }
}
