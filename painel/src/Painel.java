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
    static final String VPN="com.tailscale.ipn";
    private final Handler relogio=new Handler(Looper.getMainLooper());
    private final Runnable ciclo=new Runnable(){public void run(){atualizar();relogio.postDelayed(this,3000);}};
    private final SharedPreferences.OnSharedPreferenceChangeListener mudou=(p,k) -> atualizar();
    private final String[] ABAS={Fala.t("Início","Home"),Fala.t("Jogar","Play"),Fala.t("Controle","Controls"),Fala.t("Atividade","Activity")};
    private static final int[] DESENHOS={R.drawable.i_casa,R.drawable.i_jogar,R.drawable.i_controle,R.drawable.i_atividade};
    // Nome, brilho em %, minutos de tela. Um modo so junta ajustes que o dono ja podia fazer um por um.
    private final Object[][] MODOS={{Fala.t("Modo jogo","Game mode"),100,30,R.drawable.i_controle},{Fala.t("Filme","Movie"),60,60,R.drawable.i_filme},{Fala.t("Economizar","Save power"),30,1,R.drawable.i_folha}};
    private final java.util.concurrent.ExecutorService fundo=java.util.concurrent.Executors.newSingleThreadExecutor();
    private Visual v;
    private SharedPreferences prefs;
    private AudioManager audio;
    private final LinearLayout[] paginas=new LinearLayout[4];
    private final TextView[] abas=new TextView[4];
    private final Bloco[] modos=new Bloco[3];
    private final ImageView[] marcas=new ImageView[6], assuntos=new ImageView[6];
    private final TextView[] itens=new TextView[6]; private final View[] quadros=new View[6];
    private int aba; private Console desenho;
    private TextView hora, chamada, motivo, estado, explica, resumo;
    private Button pausar, prazo, detalhes, jogarJa;
    private LinearLayout pedidos, apps;
    private Bloco tela, vpn, wifi, sono, fone;
    private Medidor anel;
    private Grafico grafico;
    private SeekBar brilho, volume;
    private TextView vBrilho, vVolume;
    private boolean vpnMudando, radar;
    private Runnable conferirVpn;
    private volatile String hub="", forca="";
    private Button carga;
    private long botao;
    // O toque vale pelo que esta escrito no botao: o prazo pode vencer entre o desenho e o dedo.
    private boolean viuPausa, viuPrazo;

    /** Um quadro da grade: icone, titulo, valor grande e detalhe. */
    private final class Bloco {
        final LinearLayout raiz; final ImageView icone; final TextView titulo, valor, detalhe; final String nome;
        Bloco(LinearLayout pai,int id,String nome,View.OnClickListener acao){
            this.nome=nome;
            raiz=v.caixa(true); raiz.setPadding(v.dp(18),v.dp(10),v.dp(14),v.dp(10)); raiz.setMinimumHeight(v.dp(88));
            raiz.setGravity(Gravity.CENTER_VERTICAL);
            v.destaque(raiz); raiz.setOnClickListener(acao);
            LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); raiz.addView(topo);
            icone=v.icone(topo,id,Visual.CLARO,28);
            titulo=v.texto(topo,nome,15,Visual.CINZA,false); titulo.setPadding(v.dp(10),0,0,0);
            valor=v.texto(raiz,"",22,Visual.CLARO,false); valor.setMaxLines(1); valor.setEllipsize(TextUtils.TruncateAt.END);
            valor.setPadding(0,v.dp(4),0,0);
            detalhe=v.texto(raiz,"",14,Visual.CINZA,false); detalhe.setMaxLines(2); detalhe.setEllipsize(TextUtils.TruncateAt.END);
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
            detalhe.setTextColor(ativo?0xffd6e6ff:Visual.CINZA); titulo.setTextColor(ativo?0xffd6e6ff:Visual.CINZA);
            valor.setText(a); valor.setTextSize(a.length()>15?17:22); detalhe.setText(b);
            raiz.setContentDescription(a.equals(nome)?nome+". "+b:nome+": "+a+". "+b);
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
        inicio(paginas[0]); jogar(paginas[1]); controle(paginas[2]); atividade(paginas[3]);
        ir(salvo==null?pedida(getIntent(),0):salvo.getInt("aba",0));
        fundo.execute(this::listarApps);
        Registro.ligar(this);
    }
    @Override protected void onNewIntent(Intent i){super.onNewIntent(i); setIntent(i); ir(pedida(i,aba));}
    private static int pedida(Intent i,int senao){int n=i.getIntExtra("aba",senao); return n<0||n>3?senao:n;}
    @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putInt("aba",aba);}
    @Override protected void onDestroy(){fundo.shutdownNow();super.onDestroy();}
    /** L1 e R1 trocam de aba, como nos menus de console. */
    private void tocou(){boolean novo=botao==0; botao=android.os.SystemClock.elapsedRealtime(); if(novo)atualizar();}
    // So para o desenho: o evento segue normal e continua movendo o foco.
    @Override public boolean dispatchGenericMotionEvent(MotionEvent e){
        if(anel!=null&&e.isFromSource(InputDevice.SOURCE_JOYSTICK)&&e.getActionMasked()==MotionEvent.ACTION_MOVE){
            anel.ler(e); desenho.ler(e); float h=e.getAxisValue(MotionEvent.AXIS_HAT_X),v=e.getAxisValue(MotionEvent.AXIS_HAT_Y);
            lado(h<-.5f,KeyEvent.KEYCODE_DPAD_LEFT); lado(h>.5f,KeyEvent.KEYCODE_DPAD_RIGHT); lado(v<-.5f,KeyEvent.KEYCODE_DPAD_UP); lado(v>.5f,KeyEvent.KEYCODE_DPAD_DOWN);
            if(Math.abs(anel.x)+Math.abs(anel.y)+Math.abs(anel.z)+Math.abs(anel.rz)+Math.abs(h)+Math.abs(v)>.5f)tocou();
        }
        return super.dispatchGenericMotionEvent(e);
    }
    private void lado(boolean sim,int k){for(Console c:new Console[]{anel,desenho})if(sim)c.apertar(k); else c.soltar(k);}
    @Override public boolean dispatchKeyEvent(KeyEvent e){
        int k=e.getKeyCode();
        if(anel!=null&&(KeyEvent.isGamepadButton(k)||e.isFromSource(InputDevice.SOURCE_GAMEPAD))){
            if(e.getAction()==KeyEvent.ACTION_DOWN){anel.apertar(k); desenho.apertar(k); tocou();} else {anel.soltar(k); desenho.soltar(k);}
        }
        if(k!=KeyEvent.KEYCODE_BUTTON_L1&&k!=KeyEvent.KEYCODE_BUTTON_R1)return super.dispatchKeyEvent(e);
        if(e.getAction()==KeyEvent.ACTION_DOWN&&e.getRepeatCount()==0){
            ir((aba+(k==KeyEvent.KEYCODE_BUTTON_R1?1:3))%4);
        }
        return true;
    }
    private void ir(int n){
        aba=n;
        for(int i=0;i<4;i++){
            paginas[i].setVisibility(i==n?View.VISIBLE:View.GONE);
            abas[i].setTextColor(i==n?Visual.CLARO:Visual.CINZA); abas[i].setSelected(i==n);
            abas[i].setBackground(v.tocavel(i==n?Visual.CARTAO_ATIVO:0,20));
            abas[i].getCompoundDrawablesRelative()[0].setTint(i==n?Visual.CLARO:Visual.CINZA);
        }
        // A pagina que tinha o foco pode ter sumido. No Inicio, o X ja abre o PS5; L1 e R1 trocam de aba de qualquer lugar.
        (n==0?jogarJa:abas[n]).requestFocus();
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
        // Com a letra do sistema grande o nome empurraria o relogio para fora.
        View lingua=getResources().getConfiguration().fontScale>1.05f?v.redondo(t,R.drawable.i_idioma,Fala.t("Idioma","Language"),x -> ajustes()):v.pequeno(t,R.drawable.i_idioma,nomeIdioma(),x -> ajustes());
        ((LinearLayout.LayoutParams)lingua.getLayoutParams()).rightMargin=v.dp(18);
        hora=v.texto(t,"",22,Visual.CLARO,false);
    }
    private static final String[][] IDIOMAS={{"pt-BR","Português"},{"en","English"},{"es","Español"},{"fr","Français"},{"de","Deutsch"},{"ja","日本語"},{"ko","한국어"},{"zh","中文"},{"vi","Tiếng Việt"},{"ru","Русский"}};
    private static String nomeIdioma(){for(String[] i:IDIOMAS)if(i[0].startsWith(Locale.getDefault().getLanguage()))return i[1]; return "English";}
    /** O Android guarda o idioma de cada app e refaz as telas sozinho. */
    private void ajustes(){
        android.app.Dialog j=new android.app.Dialog(this,android.R.style.Theme_Material_Dialog_NoActionBar);
        LinearLayout c=v.caixa(true); c.setPadding(v.dp(26),v.dp(22),v.dp(26),v.dp(24)); c.setBackground(v.forma(0xff10151f,Visual.BORDA,1,26));
        LinearLayout t=v.caixa(false); t.setGravity(Gravity.CENTER_VERTICAL); c.addView(t);
        v.icone(t,R.drawable.i_idioma,Visual.CLARO,32); v.texto(t,Fala.t("Idioma","Language"),24,Visual.CLARO,false).setPadding(v.dp(12),0,0,0);
        android.app.LocaleManager m=getSystemService(android.app.LocaleManager.class); boolean igual=m.getApplicationLocales().isEmpty(); LinearLayout f=null; Button atual=null;
        for(int i=0;i<IDIOMAS.length;i++){
            if(i%5==0){f=v.caixa(false); f.setPadding(0,v.dp(10),0,0); c.addView(f);}
            String[] q=IDIOMAS[i]; boolean este=!igual&&q[1].equals(nomeIdioma());
            Button b=v.botao(f,este?Visual.CARTAO_ATIVO:0x1affffff,Visual.CLARO,48); b.setText(q[1]); b.setSingleLine(); b.setPadding(v.dp(4),0,v.dp(4),0); if(este)atual=b;
            LinearLayout.LayoutParams lp=(LinearLayout.LayoutParams)b.getLayoutParams(); lp.width=0; lp.weight=1; if(i%5>0)lp.leftMargin=v.dp(8);
            b.setOnClickListener(x -> {j.dismiss(); m.setApplicationLocales(android.os.LocaleList.forLanguageTags(q[0]));});
        }
        Button portal=v.botao(c,igual?Visual.CARTAO_ATIVO:0x1affffff,Visual.CLARO,48); portal.setText(Fala.t("Igual ao do Portal","Same as the Portal"));
        portal.setOnClickListener(x -> {j.dismiss(); m.setApplicationLocales(android.os.LocaleList.getEmptyLocaleList());});
        // O Portal religa o controle a cada vez que acorda, e alguns apps de jogo abrem com esse aviso.
        ComponentName aviso=new ComponentName(this,"org.portalmcp.painel.AoAcordar");
        Button s=opcao(c,R.drawable.i_lua,textoAcordar(aviso)); ((LinearLayout.LayoutParams)s.getLayoutParams()).topMargin=v.dp(24);
        s.setOnClickListener(x -> {
            boolean novo=!barrando(aviso);
            getPackageManager().setComponentEnabledSetting(aviso,novo?PackageManager.COMPONENT_ENABLED_STATE_ENABLED:PackageManager.COMPONENT_ENABLED_STATE_DISABLED,PackageManager.DONT_KILL_APP);
            v.rotulo(s,R.drawable.i_lua,textoAcordar(aviso)); if(novo)v.aviso(Fala.t("Se o Android perguntar, escolha Portal MCP e Sempre. Se outro app ainda abrir, limpe o padrão dele em Configurações.","If Android asks, choose Portal MCP and Always. If another app still opens, clear its defaults in Settings."));
        });
        ScrollView r=new ScrollView(this); r.addView(c); j.setContentView(r);
        j.getWindow().setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(0)); j.show(); j.getWindow().setLayout(v.dp(760),-2); (atual==null?portal:atual).requestFocus();
    }
    private boolean barrando(ComponentName n){return getPackageManager().getComponentEnabledSetting(n)==PackageManager.COMPONENT_ENABLED_STATE_ENABLED;}
    private String textoAcordar(ComponentName n){return barrando(n)?Fala.t("Segurar apps que abrem sozinhos ao acordar: ligado","Hold back apps that open on wake: on"):Fala.t("Segurar apps que abrem sozinhos ao acordar: desligado","Hold back apps that open on wake: off");}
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
        LinearLayout heroi=cartao(cima,1.75f);
        LinearLayout alto=v.caixa(false); alto.setGravity(Gravity.CENTER_VERTICAL); heroi.addView(alto,new LinearLayout.LayoutParams(-1,0,1));
        LinearLayout fala=v.caixa(true); alto.addView(fala,new LinearLayout.LayoutParams(0,-2,1));
        chamada=v.texto(fala,"",30,Visual.CLARO,false);
        motivo=v.texto(fala,"",16,Visual.CINZA,false); motivo.setMaxLines(3); motivo.setPadding(0,v.dp(4),v.dp(8),v.dp(4));
        anel=new Medidor(this); alto.addView(anel,new LinearLayout.LayoutParams(v.dp(262),v.dp(130)));
        // Abrir o PS5 e o que o dono mais faz: um botao grande, antes de tudo.
        LinearLayout acoes=v.caixa(false); acoes.setGravity(Gravity.CENTER_VERTICAL); LinearLayout.LayoutParams la=new LinearLayout.LayoutParams(-1,-2); la.topMargin=v.dp(10); heroi.addView(acoes,la);
        jogarJa=v.botao(acoes,Visual.CARTAO_ATIVO,Visual.CLARO,58); jogarJa.setTextSize(22); v.rotulo(jogarJa,R.drawable.i_jogar,Fala.t("Jogar","Play"));
        jogarJa.setLayoutParams(new LinearLayout.LayoutParams(0,-2,1.25f)); jogarJa.setOnClickListener(x -> jogarEmCasa());
        detalhes=v.botao(acoes,0x1fffffff,Visual.CLARO,58); v.rotulo(detalhes,R.drawable.i_certo,Fala.t("Ver a checagem","See the checklist")); detalhes.setMaxLines(1);
        LinearLayout.LayoutParams ld=new LinearLayout.LayoutParams(0,-2,1); ld.leftMargin=v.dp(12); detalhes.setLayoutParams(ld); detalhes.setOnClickListener(x -> ir(1));
        // A porcentagem e onde o dono procura a bateria.
        anel.setOnClickListener(x -> abrir(new Intent(this,Carga.class)));
        LinearLayout lado=v.caixa(true); cima.addView(lado,new LinearLayout.LayoutParams(0,-1,1));
        for(int i=0;i<3;i++){
            final int n=i; LinearLayout l=v.caixa(false); lado.addView(l,new LinearLayout.LayoutParams(-1,0,1));
            modos[i]=new Bloco(l,(Integer)MODOS[i][3],Fala.t("Modo","Mode"),x -> usarModo(n)); modos[i].deitar();
        }
        LinearLayout meio=v.caixa(false); p.addView(meio,new LinearLayout.LayoutParams(-1,-2));
        wifi=new Bloco(meio,R.drawable.i_wifi,"Wi-Fi",x -> abrir(new Intent(Settings.ACTION_WIFI_SETTINGS)));
        vpn=new Bloco(meio,R.drawable.i_rede,"Tailscale",x -> mudarVpn());
        vpn.raiz.setOnLongClickListener(x -> {abrirApp(VPN);return true;});
        sono=new Bloco(meio,R.drawable.i_lua,Fala.t("Hora de dormir","Sleep timer"),x -> mudarSono());
        fone=new Bloco(meio,R.drawable.i_bluetooth,"Bluetooth",x -> abrir(new Intent(Settings.ACTION_BLUETOOTH_SETTINGS)));
        HorizontalScrollView rolar=new HorizontalScrollView(this); rolar.setHorizontalScrollBarEnabled(false); rolar.setClipToPadding(false);
        apps=v.caixa(false); rolar.addView(apps); p.addView(rolar,new LinearLayout.LayoutParams(-1,-2));
        atalho(Fala.t("Depuração","Debugging"),getDrawable(R.drawable.i_pc),new Intent(Settings.ACTION_APPLICATION_DEVELOPMENT_SETTINGS),true);
    }
    private void jogar(LinearLayout p){
        LinearLayout l=v.caixa(false); p.addView(l,new LinearLayout.LayoutParams(-1,0,1));
        LinearLayout c=cartao(l,1.1f);
        LinearLayout cima=v.caixa(false); cima.setGravity(Gravity.CENTER_VERTICAL); c.addView(cima);
        // Com o jogo dentro sao tres botoes, e o titulo ficava espremido em pe.
        if(Fora.jogoDentro(this)==null)v.texto(cima,Fala.t("Antes de jogar","Before you play"),22,Visual.CLARO,false).setLayoutParams(new LinearLayout.LayoutParams(0,-2,1));
        v.pequeno(cima,R.drawable.i_jogar,Fora.jogoDentro(this)!=null?Fala.t("Jogar","Play"):Fala.t("Em casa","At home"),x -> jogarEmCasa());
        if(Fora.jogoDentro(this)!=null)v.pequeno(cima,R.drawable.i_controle,Fala.t("Consoles","Consoles"),x -> abrir(new Intent().setClassName(this,"com.metallic.chiaki.main.MainActivity")));
        v.pequeno(cima,R.drawable.i_sair_casa,Fala.t("Fora de casa","Away from home"),x -> abrir(new Intent(this,Fora.class)));
        // Dois por fila, iguais aos da direita: o desenho diz o assunto e o canto diz se esta certo.
        int[] desenhos={R.drawable.i_controle,R.drawable.i_bateria,R.drawable.i_calor,R.drawable.i_wifi,R.drawable.i_espaco,R.drawable.i_lua};
        String[] nomes={Fala.t("Controles","Controls"),Fala.t("Bateria","Battery"),Fala.t("Temperatura","Temperature"),"Wi-Fi",Fala.t("Espaço livre","Free space"),Fala.t("Tela apaga em","Screen turns off in")};
        LinearLayout fila=null;
        for(int i=0;i<6;i++){
            if(i%2==0){fila=v.caixa(false); LinearLayout.LayoutParams f=new LinearLayout.LayoutParams(-1,0,1); f.topMargin=v.dp(10); c.addView(fila,f);}
            LinearLayout q=v.caixa(true); LinearLayout.LayoutParams vao=new LinearLayout.LayoutParams(0,-1,1); if(i%2==1)vao.leftMargin=v.dp(10); fila.addView(q,vao);
            q.setPadding(v.dp(14),v.dp(12),v.dp(14),v.dp(10)); q.setMinimumHeight(v.dp(88));
            LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); q.addView(topo);
            // Nome em cima, valor grande embaixo, cada um em uma linha so. A frase inteira fica na aba Inicio e para o leitor de tela.
            assuntos[i]=v.icone(topo,desenhos[i],Visual.AZUL,24);
            TextView nome=v.texto(topo,nomes[i],15,Visual.CINZA,false); nome.setPadding(v.dp(10),0,v.dp(6),0);
            nome.setSingleLine(); nome.setEllipsize(android.text.TextUtils.TruncateAt.END); nome.setLayoutParams(new LinearLayout.LayoutParams(0,-2,1));
            marcas[i]=v.icone(topo,R.drawable.i_certo,Visual.AZUL,20);
            itens[i]=v.texto(q,"",24,Visual.CLARO,false); itens[i].setGravity(Gravity.CENTER_VERTICAL); itens[i].setMaxLines(1);
            itens[i].setLayoutParams(new LinearLayout.LayoutParams(-1,0,1));
            itens[i].setAutoSizeTextTypeUniformWithConfiguration(14,24,1,android.util.TypedValue.COMPLEX_UNIT_SP); quadros[i]=q;
            // Cada item abre o lugar onde se resolve. Temperatura nao tem tela propria.
            Intent onde=i==0?new Intent(this,Treino.class):i==1?new Intent(Intent.ACTION_POWER_USAGE_SUMMARY):i==3?new Intent(Settings.ACTION_WIFI_SETTINGS):i==4?new Intent(Settings.ACTION_INTERNAL_STORAGE_SETTINGS):i==5?new Intent(Settings.ACTION_DISPLAY_SETTINGS):null;
            q.setBackground(v.tocavel(0x14ffffff,16));
            if(onde!=null){v.destaque(q); q.setOnClickListener(z -> abrir(onde));}
        }
        LinearLayout d=v.caixa(true); l.addView(d,new LinearLayout.LayoutParams(0,-1,1));
        controles(d);
        LinearLayout t=linha(d), u=linha(d), w=linha(d);
        tela=new Bloco(t,R.drawable.i_lua,Fala.t("Tela apaga em","Screen turns off in"),x -> mudarTela()); tela.deitar();
        atalhoTeste(t,R.drawable.i_controle,Fala.t("Controle","Controls"),Fala.t("Botões e analógicos","Buttons and sticks"),Treino.class);
        atalhoTeste(u,R.drawable.i_vibrar,Fala.t("Vibração","Rumble"),Fala.t("Gatilhos e movimento","Triggers and motion"),Testar.class);
        atalhoTeste(u,R.drawable.i_toque,Fala.t("Toque na tela","Touchscreen"),Fala.t("Acha áreas mortas","Finds dead areas"),Toque.class);
        atalhoTeste(w,R.drawable.i_volume,Fala.t("Som","Sound"),Fala.t("Atraso e os dois lados","Delay and both sides"),Som.class);
        atalhoTeste(w,R.drawable.i_bateria,Fala.t("Bateria","Battery"),Fala.t("Carga e teste do cabo","Charge and cable test"),Carga.class);
    }
    /** Uma aba como as outras: L1 e R1 passam por ela. O teste completo abre noutra tela, porque la eles sao botoes do teste. */
    private void controle(LinearLayout p){
        LinearLayout l=v.caixa(false); p.addView(l,new LinearLayout.LayoutParams(-1,0,1));
        LinearLayout c=cartao(l,1.75f); c.setGravity(Gravity.CENTER_HORIZONTAL);
        desenho=new Console(this); desenho.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO); c.addView(desenho,new LinearLayout.LayoutParams(-1,0,1));
        TextView d=v.texto(c,Fala.t("Aperte um botão ou mova um analógico","Press a button or move a stick"),16,Visual.CINZA,false); d.setPadding(0,v.dp(8),0,v.dp(10));
        Button b=v.botao(c,Visual.CLARO,Visual.FUNDO,46); v.rotulo(b,R.drawable.i_controle,Fala.t("Teste completo","Full test")); b.setPadding(v.dp(24),0,v.dp(24),0);
        b.getLayoutParams().width=-2; b.setOnClickListener(x -> abrir(new Intent(this,Treino.class)));
        LinearLayout e=v.caixa(true); l.addView(e,new LinearLayout.LayoutParams(0,-1,1));
        atalhoTeste(linha(e),R.drawable.i_vibrar,Fala.t("Vibração","Rumble"),Fala.t("Gatilhos e movimento","Triggers and motion"),Testar.class);
        atalhoTeste(linha(e),R.drawable.i_alvo,Fala.t("Calibrar","Calibrate"),Fala.t("Analógico torto ou com folga","Crooked or drifting sticks"),Calibrar.class);
        atalhoTeste(linha(e),R.drawable.i_toque,Fala.t("Toque na tela","Touchscreen"),Fala.t("Acha áreas mortas","Finds dead areas"),Toque.class);
    }
    private LinearLayout linha(LinearLayout pai){LinearLayout l=v.caixa(false); pai.addView(l,new LinearLayout.LayoutParams(-1,0,1)); return l;}
    private void atalhoTeste(LinearLayout l,int icone,String nome,String detalhe,Class<?> c){Bloco b=new Bloco(l,icone,nome,x -> abrir(new Intent(this,c))); b.deitar(); b.mostrar(nome,detalhe,false);}
    /** O nome vem da saida de som, que o Android mostra sem pedir permissao. */
    private void lerFone(){
        android.bluetooth.BluetoothAdapter b=getSystemService(android.bluetooth.BluetoothManager.class).getAdapter();
        String nome=null;
        for(android.media.AudioDeviceInfo d:audio.getDevices(AudioManager.GET_DEVICES_OUTPUTS))
            if(d.getType()==android.media.AudioDeviceInfo.TYPE_BLUETOOTH_A2DP||d.getType()==android.media.AudioDeviceInfo.TYPE_BLE_HEADSET)nome=String.valueOf(d.getProductName());
        boolean on=b!=null&&b.isEnabled();
        fone.mostrar(nome!=null?nome:on?Fala.t("Sem fone","No headphones"):Fala.t("Desligado","Off"),nome!=null?Fala.t("O som sai no fone","Sound plays on the headphones"):Fala.t("Toque para conectar","Tap to connect"),nome!=null);
    }
    private void atividade(LinearLayout p){
        LinearLayout l=v.caixa(false); p.addView(l,new LinearLayout.LayoutParams(-1,0,1));
        LinearLayout c=cartao(l,1);
        v.texto(c,Fala.t("Acesso do PC","PC access"),15,Visual.CINZA,false);
        estado=v.texto(c,"",30,Visual.CLARO,false);
        explica=v.texto(c,"",15,Visual.CINZA,false);
        pausar=v.botao(c,Visual.CLARO,Visual.FUNDO,50);
        pausar.setOnClickListener(x -> gravar(!viuPausa,0));
        prazo=v.botao(c,0x1affffff,Visual.CLARO,44);
        prazo.setOnClickListener(x -> {
            if(viuPrazo&&Acesso.pausado(prefs))atualizar(); // venceu agora: mostra a pausa, nao libera
            else gravar(false,viuPrazo?0:System.currentTimeMillis()+3_600_000L);
        });
        TextView h=v.texto(c,Fala.t("Últimos pedidos","Latest requests"),15,Visual.CINZA,false); h.setPadding(0,v.dp(14),0,v.dp(4));
        pedidos=v.caixa(true); c.addView(pedidos);
        LinearLayout g=cartao(l,1.5f);
        v.texto(g,Fala.t("Bateria nas últimas 24 horas","Battery over the last 24 hours"),15,Visual.CINZA,false);
        grafico=new Grafico(this); LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,0,1); lp.topMargin=v.dp(12);
        grafico.setMinimumHeight(v.dp(180)); g.addView(grafico,lp);
        resumo=v.texto(g,"",15,Visual.CINZA,false); resumo.setPadding(0,v.dp(12),0,0);
        LinearLayout pe=v.caixa(false); pe.setPadding(0,v.dp(10),0,0); g.addView(pe);
        Button copiar=v.botao(pe,0x1affffff,Visual.CLARO,46); v.rotulo(copiar,R.drawable.i_copiar,Fala.t("Copiar relatório","Copy report")); copiar.setOnClickListener(x -> copiarRelatorio());
        carga=v.botao(pe,0x1affffff,Visual.CLARO,46); carga.setOnClickListener(x -> mudarCarga());
        for(Button b:new Button[]{copiar,carga}){LinearLayout.LayoutParams q=(LinearLayout.LayoutParams)b.getLayoutParams(); q.width=0; q.weight=1;}
    }
    /** Para colar num pedido de ajuda, sempre em ingles. Nada de serie, conta, nome de rede ou endereco. */
    private void copiarRelatorio(){
        String versao="?"; try{versao=getPackageManager().getPackageInfo(getPackageName(),0).versionName;}catch(PackageManager.NameNotFoundException e){/* fica ? */}
        Intent i=registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        StringBuilder s=new StringBuilder("Portal MCP app "+versao+"\nDevice: "+Build.MODEL+", Android "+Build.VERSION.RELEASE+", patch "+Build.VERSION.SECURITY_PATCH+"\nLanguage: "+Locale.getDefault().getLanguage()+"\n");
        if(i!=null)s.append("Battery: ").append(i.getIntExtra("level",0)*100/Math.max(1,i.getIntExtra("scale",100))).append("%, ").append(i.getIntExtra("temperature",0)/10).append(" C\n");
        WifiInfo w=getSystemService(WifiManager.class).getConnectionInfo();
        s.append(w==null||w.getRssi()<=-127?"Wi-Fi: not connected\n":"Wi-Fi: "+w.getFrequency()+" MHz, channel "+canal(w.getFrequency())+", "+w.getRssi()+" dBm, "+w.getLinkSpeed()+" Mbps\n");
        s.append("VPN: ").append(vpnLigada()?"on":"off").append(String.format(Locale.ROOT,"\nFree storage: %.1f GB\n",getFilesDir().getUsableSpace()/1e9));
        int achou=0;
        for(int id:InputDevice.getDeviceIds()){
            InputDevice d=InputDevice.getDevice(id);
            if(d==null||(d.getSources()&InputDevice.SOURCE_GAMEPAD)!=InputDevice.SOURCE_GAMEPAD&&(d.getSources()&InputDevice.SOURCE_JOYSTICK)!=InputDevice.SOURCE_JOYSTICK)continue;
            achou++; s.append(String.format(Locale.ROOT,"Controller: %04x:%04x, vibrators %d, accelerometer %s, gyroscope %s\n",d.getVendorId(),d.getProductId(),d.getVibratorManager().getVibratorIds().length,
                d.getSensorManager().getDefaultSensor(android.hardware.Sensor.TYPE_ACCELEROMETER)!=null?"yes":"no",d.getSensorManager().getDefaultSensor(android.hardware.Sensor.TYPE_GYROSCOPE)!=null?"yes":"no"));
        }
        if(achou==0)s.append("Controller: none found\n");
        getSystemService(ClipboardManager.class).setPrimaryClip(ClipData.newPlainText("Portal MCP",s.toString().trim()));
        v.aviso(Fala.t("Copiado, sem dado pessoal. Cole onde for pedir ajuda.","Copied, with no personal data. Paste it where you ask for help."));
    }
    private void usarModo(int n){
        if(!podeAjustar())return;
        boolean filme=Filme.ligado(this);
        if(filme&&!Filme.desligar(this)){v.aviso(Fala.t("O Android recusou parte da mudança.","Android rejected part of the change.")); return;}
        if(n==1){
            if(filme)v.aviso(Fala.t("Tudo voltou como estava.","Everything is back as it was.")+(economia()?" "+Fala.t("A economia do Android continua ligada.","Android Battery Saver is still on."):""));
            else prepararFilme();
            atualizar(); return;
        }
        boolean certo=Settings.System.putInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS_MODE,0)
            &Settings.System.putInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS,(Integer)MODOS[n][1]*255/100)
            &Settings.System.putInt(getContentResolver(),Settings.System.SCREEN_OFF_TIMEOUT,(Integer)MODOS[n][2]*60_000);
        v.aviso(certo?Fala.t("Modo ","")+MODOS[n][0]+Fala.t(" ligado"," mode on"):Fala.t("O Android recusou parte da mudança.","Android rejected part of the change.")); atualizar();
    }
    private boolean economia(){return getSystemService(PowerManager.class).isPowerSaveMode();}
    /** Antes do filme: escolhe o brilho e oferece o resto. Economia, Bluetooth e Desempenho so o dono muda, na tela do Android. */
    private void prepararFilme(){
        android.app.Dialog j=new android.app.Dialog(this,android.R.style.Theme_Material_Dialog_NoActionBar);
        LinearLayout c=v.caixa(true); c.setPadding(v.dp(26),v.dp(22),v.dp(26),v.dp(24)); c.setBackground(v.forma(0xff10151f,Visual.BORDA,1,26));
        LinearLayout t=v.caixa(false); t.setGravity(Gravity.CENTER_VERTICAL); t.setPadding(0,0,0,v.dp(8)); c.addView(t);
        v.icone(t,R.drawable.i_filme,Visual.CLARO,32); v.texto(t,Fala.t("Modo filme","Movie mode"),24,Visual.CLARO,false).setPadding(v.dp(12),0,0,0);
        TextView valor=new TextView(this); SeekBar s=barra(c,R.drawable.i_brilho,Fala.t("Brilho","Brightness"),valor,100);
        s.setMin(10); s.setProgress(Filme.brilho(this)); valor.setText(Filme.brilho(this)+"%");
        s.setOnSeekBarChangeListener(new Mover(){void mudar(int n){Filme.escolher(Painel.this,n); valor.setText(n+"%");}});
        Button eco=opcao(c,R.drawable.i_folha,textoEconomia()); eco.setOnClickListener(x -> abrir(new Intent(Settings.ACTION_BATTERY_SAVER_SETTINGS)));
        // O dono liga na tela do Android e volta para esta janela.
        c.getViewTreeObserver().addOnWindowFocusChangeListener(foco -> {if(foco)v.rotulo(eco,R.drawable.i_folha,textoEconomia());});
        opcao(c,R.drawable.i_bluetooth,Fala.t("Sem fone sem fio? Desligar o Bluetooth","No wireless headphones? Turn off Bluetooth")).setOnClickListener(x -> abrir(new Intent(Settings.ACTION_BLUETOOTH_SETTINGS)));
        if(vpnLigada()){
            Button q=opcao(c,R.drawable.i_rede,Fala.t("Pausar o Tailscale. O PC perde a conexão por ele","Pause Tailscale. The PC loses that connection"));
            q.setOnClickListener(x -> {q.setEnabled(false); q.setAlpha(.4f); Filme.pausouVpn(this,true); mudarVpn();});
        }
        if(forca.equals("1"))v.texto(c,Fala.t("O Desempenho do Q-HEN está ligado e gasta mais. Desligue nos ajustes rápidos.","Q-HEN Performance is on and uses more power. Turn it off in Quick Settings."),14,Visual.AMBAR,false).setPadding(0,v.dp(10),0,0);
        LinearLayout f=v.caixa(false); f.setPadding(0,v.dp(18),0,0); c.addView(f);
        Button nao=v.botao(f,0x1affffff,Visual.CLARO,50), sim=v.botao(f,Visual.CLARO,Visual.FUNDO,50);
        ((LinearLayout.LayoutParams)nao.getLayoutParams()).width=v.dp(150); LinearLayout.LayoutParams q=(LinearLayout.LayoutParams)sim.getLayoutParams(); q.width=0; q.weight=1;
        nao.setText(Fala.t("Cancelar","Cancel")); nao.setOnClickListener(x -> j.cancel());
        v.rotulo(sim,R.drawable.i_filme,Fala.t("Ligar","Turn on"));
        sim.setOnClickListener(x -> {
            j.dismiss();
            if(!Filme.ligar(this,(Integer)MODOS[1][2])){v.aviso(Fala.t("O Android recusou a mudança.","Android rejected the change.")); return;}
            v.aviso(Fala.t("Modo ","")+MODOS[1][0]+Fala.t(" ligado"," mode on")); atualizar();
        });
        ScrollView r=new ScrollView(this); r.addView(c); j.setContentView(r); j.setOnCancelListener(x -> {largarVpn(); Filme.desligar(this);});
        j.getWindow().setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(0)); j.show(); j.getWindow().setLayout(v.dp(600),-2); sim.requestFocus();
    }
    private String textoEconomia(){return economia()?Fala.t("Economia do Android: ligada","Android Battery Saver: on"):Fala.t("Economia do Android: desligada. Toque para abrir","Android Battery Saver: off. Tap to open");}
    private Button opcao(LinearLayout pai,int icone,String texto){Button b=v.botao(pai,0x1affffff,Visual.CLARO,48); v.rotulo(b,icone,texto); return b;}
    private void mudarCarga(){
        SharedPreferences p=getSharedPreferences("bateria",0); boolean novo=!p.getBoolean("aviso80",false);
        if(novo&&checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS},1);
        p.edit().putBoolean("aviso80",novo).apply(); atualizar();
    }
    @Override public void onRequestPermissionsResult(int n,String[] nomes,int[] r){
        if(r.length>0&&r[0]!=PackageManager.PERMISSION_GRANTED){
            getSharedPreferences("bateria",0).edit().putBoolean("aviso80",false).apply();
            v.aviso(Fala.t("Sem permissão de aviso, fica desligado.","Without notification permission it stays off.")); atualizar();
        }
    }
    private void gravar(boolean pausa,long ate){
        if(!Acesso.mudar(prefs,pausa,ate))v.aviso(Fala.t("Falha ao salvar. Confira antes de sair.","Could not save. Check before leaving."));
        atualizar();
    }
    private void controles(LinearLayout pai){
        LinearLayout l=v.caixa(true); pai.addView(l,new LinearLayout.LayoutParams(-1,-2));
        vBrilho=new TextView(this); vVolume=new TextView(this);
        brilho=barra(l,R.drawable.i_brilho,Fala.t("Brilho","Brightness"),vBrilho,255);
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
                if(audio.getStreamVolume(AudioManager.STREAM_MUSIC)!=s.getProgress())v.aviso(Fala.t("O volume deste Portal só muda nos botões.","On this Portal, volume only changes with the buttons."));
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
        TextView t=v.texto(a,nome,13,Visual.CLARO,false); t.getLayoutParams().width=-1; t.setGravity(Gravity.CENTER); t.setPadding(0,v.dp(6),0,0); t.setMaxLines(1); t.setEllipsize(TextUtils.TruncateAt.END);
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(v.dp(112),-2);
        lp.setMargins(v.dp(6),v.dp(6),v.dp(6),v.dp(6)); apps.addView(a,lp);
    }
    private void abrir(Intent i){
        try{startActivity(i);}catch(ActivityNotFoundException|SecurityException e){v.aviso(Fala.t("O Portal não tem essa tela.","This Portal does not have that screen."));}
    }
    private void abrirApp(String pacote){
        Intent i=getPackageManager().getLaunchIntentForPackage(pacote);
        if(i==null)v.aviso(Fala.t("O Tailscale não está instalado.","Tailscale is not installed.")); else abrir(i);
    }

    private boolean podeAjustar(){
        if(Settings.System.canWrite(this))return true;
        v.aviso(Fala.t("Permita uma vez e volte para cá.","Allow it once, then come back here."));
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
            v.aviso(Fala.t("O Android recusou a mudança.","Android rejected the change."));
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
    /** Em casa o Tailscale so da a volta. Pausa, espera soltar e abre o jogo; se o dono sair daqui antes, nao abre nada por cima. */
    private void jogarEmCasa(){
        Intent dentro=Fora.jogoDentro(this); if(dentro!=null){abrir(dentro);return;}
        String jogo=Fora.acharJogo(this);
        if(jogo.isEmpty()){v.aviso(Fala.t("Não achei nenhum. O Chiaki é um deles.","None found. Chiaki is one of them."));return;}
        Intent i=getPackageManager().getLaunchIntentForPackage(jogo.substring(0,jogo.indexOf('\n')));
        if(i==null)return;
        if(!vpnLigada()){abrir(i);return;}
        if(vpnMudando)return;
        vpnMudando=true; v.aviso(Fala.t("Pausando o Tailscale…","Pausing Tailscale…"));
        sendBroadcast(new Intent(VPN+".DISCONNECT_VPN").setClassName(VPN,VPN+".IPNReceiver"));
        esperarPausa(i,14);
    }
    private void esperarPausa(Intent jogo,int vezes){
        relogio.postDelayed(() -> {
            boolean ligada=vpnLigada();
            if(ligada&&vezes>0&&!isDestroyed()){esperarPausa(jogo,vezes-1);return;}
            vpnMudando=false;
            if(isDestroyed()||!hasWindowFocus())return;
            if(ligada)v.aviso(Fala.t("O Tailscale não pausou. Abrindo assim mesmo.","Tailscale did not pause. Opening anyway."));
            abrir(jogo);
        },500);
    }
    // O Tailscale oferece estes dois comandos para outros apps. Entrar na conta continua sendo nele.
    private void mudarVpn(){
        if(vpnMudando)return;
        boolean ligar=!vpnLigada();
        if(getPackageManager().getLaunchIntentForPackage(VPN)==null){v.aviso(Fala.t("O Tailscale não está instalado.","Tailscale is not installed."));return;}
        sendBroadcast(new Intent(VPN+(ligar?".CONNECT_VPN":".DISCONNECT_VPN")).setClassName(VPN,VPN+".IPNReceiver"));
        vpnMudando=true; vpn.mostrar(ligar?Fala.t("Ligando…","Turning on…"):Fala.t("Desligando…","Turning off…"),Fala.t("Aguarde","Please wait"),ligar);
        conferirVpn=() -> {
            conferirVpn=null; vpnMudando=false;
            atualizar();
            // Com o app parado o comando nao chega: abre o Tailscale, que liga sozinho.
            if(vpnLigada()!=ligar){v.aviso(Fala.t("Abrindo o Tailscale para concluir.","Opening Tailscale to finish."));abrirApp(VPN);}
        };
        relogio.postDelayed(conferirVpn,7000);
    }
    /** Quem saiu daqui ou cancelou nao quer o Tailscale abrindo por cima do jogo. */
    private void largarVpn(){
        if(conferirVpn==null)return;
        relogio.removeCallbacks(conferirVpn); conferirVpn=null; vpnMudando=false;
    }
    @Override protected void onPause(){largarVpn(); super.onPause();}

    @Override public void onStart(){super.onStart();prefs.registerOnSharedPreferenceChangeListener(mudou);relogio.post(ciclo);}
    @Override public void onStop(){
        anel.soltarTudo(); desenho.soltarTudo(); desenho.recomecar(); relogio.removeCallbacks(ciclo); prefs.unregisterOnSharedPreferenceChangeListener(mudou); super.onStop();
    }
    private static String hora(long t){return new SimpleDateFormat("HH:mm",Locale.ROOT).format(new Date(t));}
    private static String duracao(long min){return (min<60?min+" min":min/60+" h"+(min%60==0?"":(min%60<10?" 0":" ")+min%60)).replace(' ','\u00a0');} // nao quebra a linha no meio do tempo
    private static String gb(double bytes){return String.format(Fala.pt()?Locale.GERMANY:Locale.ROOT,"%.1f GB",bytes/1e9);}

    private void atualizar(){
        boolean pausa=Acesso.pausado(prefs); long ate=prefs.getLong("ate",0); int cor=pausa?Visual.AMBAR:Visual.CLARO;
        viuPausa=pausa; viuPrazo=!pausa&&ate>0;
        if(!estado.getText().toString().equals(pausa?Fala.t("Pausado","Paused"):Fala.t("Permitido","Allowed")))pausar.setBackground(v.tocavel(cor,16));
        estado.setText(pausa?Fala.t("Pausado","Paused"):Fala.t("Permitido","Allowed")); estado.setTextColor(pausa?Visual.AMBAR:Visual.CLARO);
        explica.setText(pausa?Fala.t("O PC não faz novos pedidos.","The PC cannot send new requests."):ate>0?Fala.t("Pausa sozinho às ","Pauses automatically at ")+hora(ate)+".":Fala.t("Instalar e reiniciar pedem confirmação no PC.","Installs and restarts ask for confirmation on the PC."));
        v.rotulo(pausar,pausa?R.drawable.i_jogar:R.drawable.i_pausa,pausa?Fala.t("Liberar acesso","Allow access"):Fala.t("Pausar acesso","Pause access"));
        abas[3].setTextColor(pausa?Visual.AMBAR:aba==3?Visual.CLARO:Visual.CINZA); // a pausa aparece em qualquer aba
        v.rotulo(prazo,R.drawable.i_lua,pausa?Fala.t("Liberar só por 1 hora","Allow for 1 hour only"):ate>0?Fala.t("Tirar o limite de tempo","Remove the time limit"):Fala.t("Pausar sozinho em 1 hora","Pause automatically in 1 hour"));
        hora.setText(hora(System.currentTimeMillis()));
        listarPedidos();
        int min=minutosTela(); tela.mostrar(tela.nome,duracao(min),min>=30);
        if(!vpnMudando){boolean on=vpnLigada(); vpn.mostrar(on?Fala.t("Ligado","On"):Fala.t("Desligado","Off"),on?Fala.t("Funciona fora de casa","Works away from home"):Fala.t("Segure para abrir o app","Hold to open the app"),on);}
        lerFone();
        long d=Dormir.quando(this,prefs);
        sono.mostrar(d==0?Fala.t("Desligada","Off"):Fala.t("Pausa às ","Pauses at ")+hora(d),d==0?Fala.t("Pausa o vídeo sozinho","Pauses the video for you"):Fala.t("Toque para mais tempo","Tap for more time"),d>0);
        int b=Settings.System.getInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS,128);
        if(!brilho.isPressed()){brilho.setProgress(b); vBrilho.setText(b*100/255+"%");}
        for(int i=0;i<3;i++){
            int q=(Integer)MODOS[i][1], m=(Integer)MODOS[i][2];
            modos[i].mostrar((String)MODOS[i][0],Fala.t("Brilho ","Brightness ")+q+Fala.t("%, tela ","%, screen ")+duracao(m),b==q*255/100&&min==m);
        }
        boolean filme=Filme.ligado(this);
        modos[1].mostrar((String)MODOS[1][0],filme?Fala.t("Ligado. Toque para voltar","On. Tap to restore"):Fala.t("Brilho ","Brightness ")+Filme.brilho(this)+Fala.t("%, tela ","%, screen ")+duracao(60),filme);
        v.rotulo(carga,R.drawable.i_sino,getSharedPreferences("bateria",0).getBoolean("aviso80",false)?Fala.t("Alerta de 80%: ligado","80% alert: on"):Fala.t("Alerta de 80%: desligado","80% alert: off"));
        if(!volume.isPressed()){
            int n=audio.getStreamVolume(AudioManager.STREAM_MUSIC); volume.setProgress(n); vVolume.setText(n*100/volume.getMax()+"%");
        }
        android.app.ActivityManager.MemoryInfo m=new android.app.ActivityManager.MemoryInfo();
        getSystemService(android.app.ActivityManager.class).getMemoryInfo(m);
        long livre=getFilesDir().getUsableSpace();
        List<long[]> niveis=Registro.ler(getSharedPreferences("bateria",0)); double espera=Registro.espera(niveis);
        resumo.setText(Fala.t("Memória livre ","Free memory ")+gb(m.availMem)+Fala.t("     Espaço livre ","     Free storage ")+gb(livre)
            +(espera<0?"":"     "+Fala.t("Em espera ","Standby ")+String.format(Fala.pt()?Locale.GERMANY:Locale.ROOT,"%.1f",espera)+Fala.t("% por hora","% per hour")));
        grafico.mostrar(niveis);
        checar(min,livre);
        try{fundo.execute(this::lerHub);}catch(java.util.concurrent.RejectedExecutionException e){/* fechando a tela */}
    }
    /** O modo do USB Hub diz se os controles estao vivos. Se o Android esconder, fica "nao sei" e nao "tudo certo". */
    private void lerHub(){hub=prop("sys.qhen.usb_device_mode"); forca=prop("sys.qhen.perf_mode");}
    private static String prop(String nome){
        try(java.io.BufferedReader r=new java.io.BufferedReader(new java.io.InputStreamReader(
                new ProcessBuilder("getprop",nome).start().getInputStream()))){
            String s=r.readLine(); return s==null?"":s.trim();
        }catch(java.io.IOException e){return "";}
    }
    private void checar(int min,long livre){
        int faltas=0; String primeira="";
        String[] ruim=new String[6], bom=new String[6];
        // Nesta tela o PC nunca manda botao: se chegou um, foi da mao do dono.
        boolean usou=botao!=0&&android.os.SystemClock.elapsedRealtime()-botao<600_000L, naoSei=!usou&&!hub.equals("0")&&!hub.equals("1");
        ruim[0]=!usou&&hub.equals("1")?Fala.t("Controles parados. Toque em USB Hub até DualSense","Controls are off. Tap USB Hub until it says DualSense"):null; bom[0]=naoSei?Fala.t("Controles: aperte um botão para testar","Controls: press a button to test"):usou?Fala.t("Controles respondendo","Controls are responding"):Fala.t("Controles ligados","Controls are on");
        Intent i=registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        int nivel=i==null?0:i.getIntExtra("level",0)*100/Math.max(1,i.getIntExtra("scale",100)), calor=i==null?0:i.getIntExtra("temperature",0)/10;
        boolean fonte=i!=null&&i.getIntExtra("plugged",0)!=0;
        anel.mostrar(nivel,fonte);
        ruim[1]=nivel<20&&!fonte?Fala.t("Bateria em ","Battery at ")+nivel+Fala.t("%, sem carregar","%, not charging"):null; bom[1]=Fala.t("Bateria em ","Battery at ")+nivel+"%"+restante(i,nivel,fonte);
        ruim[2]=calor>=45?Fala.t("Bateria quente: ","Battery is hot: ")+calor+" °C":null; bom[2]=Fala.t("Temperatura boa: ","Temperature is fine: ")+calor+" °C";
        ruim[3]=lerWifi(); bom[3]=radar?Fala.t("Wi-Fi bom. Se engasgar, use o canal 36 a 48 ou 149 no roteador","Wi-Fi is good. If it stutters, set the router to channel 36-48 or 149"):Fala.t("Wi-Fi bom para streaming","Wi-Fi is good for streaming");
        ruim[4]=livre<1_000_000_000L?Fala.t("Pouco espaço: ","Low storage: ")+gb(livre)+Fala.t(" livres"," free"):null; bom[4]=gb(livre)+Fala.t(" livres"," free");
        ruim[5]=min<5?Fala.t("A tela apaga em ","Screen turns off in ")+duracao(min):null; bom[5]=Fala.t("A tela apaga só depois de ","Screen stays on for ")+duracao(min);
        String[] curto={ruim[0]!=null?Fala.t("Parados","Off"):naoSei?Fala.t("A testar","Not tested"):usou?Fala.t("Respondendo","Responding"):Fala.t("Ligados","On"),
            nivel+"%",calor+"\u00a0°C",ruim[3]!=null?Fala.t("Atenção","Check it"):Fala.t("Bom","Good"),gb(livre).replace(' ','\u00a0'),duracao(min)};
        for(int n=0;n<6;n++){
            boolean mal=ruim[n]!=null, duvida=n==0&&naoSei;
            itens[n].setText(curto[n]); itens[n].setTextColor(mal?Visual.AMBAR:Visual.CLARO); quadros[n].setContentDescription(mal?ruim[n]:bom[n]); marcas[n].setImageResource(mal||duvida?R.drawable.i_alerta:R.drawable.i_certo);
            int cor=mal?Visual.AMBAR:duvida?Visual.CINZA:Visual.AZUL;
            marcas[n].setColorFilter(cor); assuntos[n].setColorFilter(cor);
            if(mal){faltas++; if(primeira.isEmpty())primeira=ruim[n];}
        }
        chamada.setText(faltas==0?Fala.t("Pronto para jogar","Ready to play"):faltas==1?Fala.t("Falta 1 coisa","1 thing to fix"):Fala.t("Faltam ","")+faltas+Fala.t(" coisas"," things to fix"));
        motivo.setText(faltas==0?(naoSei?Fala.t("Bateria e Wi-Fi em ordem. Aperte L1 ou R1 para testar os controles.","Battery and Wi-Fi look good. Press L1 or R1 to test the controls."):Fala.t("Controles, bateria e Wi-Fi em ordem.","Controls, battery and Wi-Fi look good.")):primeira);
    }
    private void listarPedidos(){
        pedidos.removeAllViews();
        List<String[]> h=Acesso.historico(prefs);
        if(h.isEmpty())v.texto(pedidos,Fala.t("Nenhum ainda","None yet"),15,Visual.CLARO,false);
        for(String[] l:h.subList(0,Math.min(5,h.size()))){
            TextView t=v.texto(pedidos,hora(Long.parseLong(l[0]))+"   "+Fala.tipo(l[1])+(l[3].equals("1")?"":"  ×"+l[3])+(l[2].equals("1")?Fala.t("  bloqueado","  blocked"):""),
                16,l[2].equals("1")?Visual.AMBAR:Visual.CLARO,false);
            t.setMaxLines(1); t.setPadding(0,v.dp(2),0,v.dp(2));
        }
    }
    private String restante(Intent i,int nivel,boolean fonte){
        if(i==null)return "";
        BatteryManager b=getSystemService(BatteryManager.class);
        if(fonte){
            long ms=b.computeChargeTimeRemaining();
            return nivel>=100?Fala.t(", cheia",", full"):ms>0?Fala.t(", cheia em ",", full in ")+duracao(ms/60_000):Fala.t(", carregando",", charging");
        }
        // Estimativa pelo consumo deste instante; some quando o sensor nao informa.
        long carga=b.getLongProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER), uso=Math.abs(b.getLongProperty(BatteryManager.BATTERY_PROPERTY_CURRENT_NOW));
        return carga>0&&uso>50_000&&uso<10_000_000?Fala.t(", cerca de ",", about ")+duracao(carga*60/uso):"";
    }
    private static int canal(int mhz){return mhz==2484?14:mhz<3000?(mhz-2407)/5:mhz<5900?(mhz-5000)/5:(mhz-5950)/5;}
    /** Mostra o quadro do Wi-Fi e devolve o problema para jogar, ou null. */
    @SuppressWarnings("deprecation") private String lerWifi(){
        WifiInfo w=getSystemService(WifiManager.class).getConnectionInfo();
        int s=w==null?-127:w.getRssi();
        if(s<=-127||w.getLinkSpeed()<=0){wifi.mostrar(Fala.t("Sem Wi-Fi","No Wi-Fi"),Fala.t("Toque para conectar","Tap to connect"),false);return Fala.t("Sem Wi-Fi","No Wi-Fi");}
        boolean rapido=w.getFrequency()>=4900;
        int c=canal(w.getFrequency()); radar=rapido&&c>=52&&c<=144; // faixa dividida com radar: o roteador pode trocar de canal no meio do jogo
        wifi.mostrar(s>=-60?Fala.t("Ótimo","Great"):s>=-70?Fala.t("Bom","Good"):Fala.t("Fraco","Weak"),(rapido?"5 GHz":Fala.t("2,4 GHz","2.4 GHz"))+"  ·  "+Fala.t("canal ","channel ")+canal(w.getFrequency()),s>=-60);
        return s<-70?Fala.t("Wi-Fi fraco. Chegue mais perto do roteador","Weak Wi-Fi. Move closer to the router"):rapido?null:Fala.t("Wi-Fi em 2,4 GHz. O de 5 GHz engasga menos","Wi-Fi on 2.4 GHz. 5 GHz stutters less");
    }
}
