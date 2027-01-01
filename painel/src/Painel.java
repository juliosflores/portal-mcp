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
    private Visual v;
    private SharedPreferences prefs;
    private AudioManager audio;
    private TextView estado, explica, resumo;
    private Button pausar, prazo;
    private LinearLayout pedidos, apps;
    private Bloco bateria, tela, vpn, wifi, sono;
    private SeekBar brilho, volume;
    private TextView vBrilho, vVolume;
    private boolean vpnMudando;
    // O toque vale pelo que esta escrito no botao: o prazo pode vencer entre o desenho e o dedo.
    private boolean viuPausa, viuPrazo;

    /** Um quadro da grade: icone, titulo, valor grande e detalhe. */
    private final class Bloco {
        final LinearLayout raiz; final ImageView icone; final TextView valor, detalhe; final String nome;
        Bloco(LinearLayout pai,int id,String nome,View.OnClickListener acao){
            this.nome=nome;
            raiz=v.caixa(true); raiz.setPadding(v.dp(18),v.dp(14),v.dp(14),v.dp(12)); raiz.setMinimumHeight(v.dp(112));
            raiz.setGravity(Gravity.CENTER_VERTICAL);
            raiz.setFocusable(true); raiz.setClickable(true); raiz.setOnClickListener(acao);
            LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); raiz.addView(topo);
            icone=v.icone(topo,id,Visual.VERDE,34);
            TextView t=v.texto(topo,nome,16,Visual.CINZA,false); t.setPadding(v.dp(10),0,0,0);
            valor=v.texto(raiz,"",27,Visual.CLARO,true); valor.setMaxLines(1); valor.setEllipsize(TextUtils.TruncateAt.END);
            valor.setPadding(0,v.dp(6),0,0);
            detalhe=v.texto(raiz,"",15,Visual.CINZA,false); detalhe.setMaxLines(1); detalhe.setEllipsize(TextUtils.TruncateAt.END);
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,1);
            lp.setMargins(v.dp(6),v.dp(6),v.dp(6),v.dp(6)); pai.addView(raiz,lp);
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
        LinearLayout meio=v.caixa(false); raiz.addView(meio,new LinearLayout.LayoutParams(-1,0,1));
        acesso(meio);
        LinearLayout lado=v.caixa(true); meio.addView(lado,new LinearLayout.LayoutParams(0,-1,2.1f));
        grade(lado); controles(lado);
        HorizontalScrollView rolar=new HorizontalScrollView(this); rolar.setHorizontalScrollBarEnabled(false);
        apps=v.caixa(false); rolar.addView(apps); raiz.addView(rolar,new LinearLayout.LayoutParams(-1,-2));
        atalho("Depuração",getDrawable(R.drawable.i_pc),new Intent(Settings.ACTION_APPLICATION_DEVELOPMENT_SETTINGS),true);
        new Thread(this::listarApps).start();
        pausar.requestFocus();
    }
    private void topo(LinearLayout raiz){
        LinearLayout t=v.caixa(false); t.setGravity(Gravity.CENTER_VERTICAL); t.setPadding(v.dp(6),0,v.dp(6),v.dp(6)); raiz.addView(t);
        ImageView marca=new ImageView(this); marca.setImageDrawable(getApplicationInfo().loadIcon(getPackageManager()));
        marca.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        t.addView(marca,new LinearLayout.LayoutParams(v.dp(46),v.dp(46)));
        LinearLayout nomes=v.caixa(true); nomes.setPadding(v.dp(14),0,0,0); t.addView(nomes,new LinearLayout.LayoutParams(0,-2,1));
        v.texto(nomes,"Portal MCP",23,Visual.CLARO,true);
        v.texto(nomes,"O PC no comando, com a sua permissão",13,Visual.CINZA,false);
        resumo=v.texto(t,"",14,Visual.CLARO,false); resumo.setBackground(v.forma(Visual.CARTAO,Visual.BORDA,1,16)); resumo.setPadding(v.dp(16),v.dp(6),v.dp(16),v.dp(6));
    }
    private void acesso(LinearLayout pai){
        LinearLayout c=v.caixa(true); c.setBackground(v.cartao()); c.setPadding(v.dp(22),v.dp(18),v.dp(22),v.dp(14));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,1);
        lp.setMargins(v.dp(6),v.dp(6),v.dp(6),v.dp(6)); pai.addView(c,lp);
        v.texto(c,"Acesso do PC",14,Visual.CINZA,false);
        estado=v.texto(c,"",34,Visual.VERDE,true);
        explica=v.texto(c,"",14,Visual.CINZA,false);
        pausar=v.botao(c,Visual.VERDE,Visual.FUNDO,54);
        pausar.setOnClickListener(x -> gravar(!viuPausa,0));
        prazo=v.botao(c,0x33000000,Visual.CLARO,44);
        prazo.setOnClickListener(x -> {
            if(viuPrazo&&Acesso.pausado(prefs))atualizar(); // venceu agora: mostra a pausa, nao libera
            else gravar(false,viuPrazo?0:System.currentTimeMillis()+3_600_000L);
        });
        TextView h=v.texto(c,"Últimos pedidos",14,Visual.CINZA,false); h.setPadding(0,v.dp(14),0,v.dp(4));
        pedidos=v.caixa(true); c.addView(pedidos);
    }
    private void gravar(boolean pausa,long ate){
        if(!Acesso.mudar(prefs,pausa,ate))v.aviso("Falha ao salvar. Confira antes de sair.");
        atualizar();
    }
    private void grade(LinearLayout pai){
        LinearLayout a=v.caixa(false), b=v.caixa(false);
        pai.addView(a,new LinearLayout.LayoutParams(-1,0,1)); pai.addView(b,new LinearLayout.LayoutParams(-1,0,1));
        bateria=new Bloco(a,R.drawable.i_bateria,"Bateria",x -> abrir(new Intent(Intent.ACTION_POWER_USAGE_SUMMARY)));
        tela=new Bloco(a,R.drawable.i_tela,"Tela apaga em",x -> mudarTela());
        vpn=new Bloco(a,R.drawable.i_rede,"Tailscale",x -> mudarVpn());
        vpn.raiz.setOnLongClickListener(x -> {abrirApp(VPN);return true;});
        wifi=new Bloco(b,R.drawable.i_wifi,"Wi-Fi",x -> abrir(new Intent(Settings.ACTION_WIFI_SETTINGS)));
        sono=new Bloco(b,R.drawable.i_lua,"Hora de dormir",x -> mudarSono());
        new Bloco(b,R.drawable.i_controle,"Controle",x -> abrir(new Intent(this,Treino.class)))
            .mostrar("Testar","Botões e analógicos",false);
    }
    private void controles(LinearLayout pai){
        LinearLayout l=v.caixa(false); pai.addView(l,new LinearLayout.LayoutParams(-1,-2));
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
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-2,1);
        lp.setMargins(v.dp(6),v.dp(6),v.dp(6),v.dp(6)); pai.addView(c,lp);
        v.icone(c,id,Visual.VERDE,24);
        SeekBar s=new SeekBar(this); s.setMax(max); s.setContentDescription(nome);
        s.setProgressTintList(android.content.res.ColorStateList.valueOf(Visual.VERDE));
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
        LinearLayout a=v.caixa(false); a.setGravity(Gravity.CENTER_VERTICAL); a.setPadding(v.dp(12),v.dp(8),v.dp(16),v.dp(8));
        a.setMinimumHeight(v.dp(54));
        a.setBackground(v.tocavel(Visual.CARTAO,18)); a.setFocusable(true); a.setClickable(true); a.setOnClickListener(x -> abrir(i));
        ImageView im=new ImageView(this); im.setImageDrawable(d); if(desenho)im.setColorFilter(Visual.VERDE);
        im.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        a.addView(im,new LinearLayout.LayoutParams(v.dp(34),v.dp(34)));
        TextView t=v.texto(a,nome,14,Visual.CLARO,false); t.setPadding(v.dp(10),0,0,0); t.setMaxLines(1);
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-2,-2);
        lp.setMargins(v.dp(6),v.dp(6),v.dp(2),v.dp(2)); apps.addView(a,lp);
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
        relogio.removeCallbacks(ciclo); prefs.unregisterOnSharedPreferenceChangeListener(mudou); super.onStop();
    }
    private static String hora(long t){return new SimpleDateFormat("HH:mm",Locale.ROOT).format(new Date(t));}
    private static String duracao(long min){return min<60?min+" min":min/60+" h "+(min%60<10?"0":"")+min%60;}
    private static String gb(double bytes){return String.format(Locale.GERMANY,"%.1f GB",bytes/1e9);}

    private void atualizar(){
        boolean pausa=Acesso.pausado(prefs); long ate=prefs.getLong("ate",0); int cor=pausa?Visual.AMBAR:Visual.VERDE;
        viuPausa=pausa; viuPrazo=!pausa&&ate>0;
        if(!estado.getText().toString().equals(pausa?"Pausado":"Permitido"))pausar.setBackground(v.tocavel(cor,16));
        estado.setText(pausa?"Pausado":"Permitido"); estado.setTextColor(cor);
        explica.setText(pausa?"O PC não faz novos pedidos.":ate>0?"Pausa sozinho às "+hora(ate)+".":"Instalar e reiniciar pedem confirmação no PC.");
        pausar.setText(pausa?"Liberar acesso":"Pausar acesso");
        prazo.setText(pausa?"Liberar só por 1 hora":ate>0?"Tirar o limite de tempo":"Pausar sozinho em 1 hora");
        listarPedidos(); lerBateria(); lerWifi();
        int min=minutosTela(); tela.mostrar(duracao(min),"Toque para mudar",min>=30);
        if(!vpnMudando){boolean on=vpnLigada(); vpn.mostrar(on?"Ligado":"Desligado",on?"Funciona fora de casa":"Segure para abrir o app",on);}
        long d=Dormir.quando(this,prefs);
        sono.mostrar(d==0?"Desligada":"Pausa às "+hora(d),d==0?"Pausa o vídeo sozinho":"Toque para mais tempo",d>0);
        if(!brilho.isPressed()){
            int b=Settings.System.getInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS,128);
            brilho.setProgress(b); vBrilho.setText(b*100/255+"%");
        }
        if(!volume.isPressed()){
            int n=audio.getStreamVolume(AudioManager.STREAM_MUSIC); volume.setProgress(n); vVolume.setText(n*100/volume.getMax()+"%");
        }
        android.app.ActivityManager.MemoryInfo m=new android.app.ActivityManager.MemoryInfo();
        getSystemService(android.app.ActivityManager.class).getMemoryInfo(m);
        resumo.setText("Memória livre "+gb(m.availMem)+"\nEspaço livre "+gb(getFilesDir().getUsableSpace()));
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
    private void lerBateria(){
        Intent i=registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        if(i==null)return;
        int nivel=i.getIntExtra("level",0)*100/Math.max(1,i.getIntExtra("scale",100));
        boolean fonte=i.getIntExtra("plugged",0)!=0;
        BatteryManager b=getSystemService(BatteryManager.class);
        String resta="";
        if(fonte){
            long ms=b.computeChargeTimeRemaining();
            resta=nivel>=100?"  ·  cheia":ms>0?"  ·  cheia em "+duracao(ms/60_000):"  ·  carregando";
        }else{
            // Estimativa pelo consumo deste instante; some quando o sensor nao informa.
            long carga=b.getLongProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER), uso=Math.abs(b.getLongProperty(BatteryManager.BATTERY_PROPERTY_CURRENT_NOW));
            if(carga>0&&uso>50_000&&uso<10_000_000)resta="  ·  cerca de "+duracao(carga*60/uso);
        }
        bateria.mostrar(nivel+"%",i.getIntExtra("temperature",0)/10+" °C"+resta,fonte);
    }
    @SuppressWarnings("deprecation") private void lerWifi(){
        WifiInfo w=getSystemService(WifiManager.class).getConnectionInfo();
        int s=w==null?-127:w.getRssi();
        if(s<=-127||w.getLinkSpeed()<=0){wifi.mostrar("Sem Wi-Fi","Toque para conectar",false);return;}
        wifi.mostrar(s>=-60?"Ótimo":s>=-70?"Bom":"Fraco",(w.getFrequency()>=4900?"5 GHz":"2,4 GHz")+"  ·  "+w.getLinkSpeed()+" Mbps",s>=-60);
    }
}
