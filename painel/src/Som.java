package org.portalmcp.painel;

import android.app.Activity;
import android.content.Intent;
import android.graphics.*;
import android.media.*;
import android.os.*;
import android.provider.Settings;
import android.view.*;
import android.widget.*;

/** Um clique e um clarao por segundo: o dono move a barra ate baterem juntos, e o numero e o atraso do som. */
public final class Som extends Activity {
    private static final int TAXA=48_000;
    private final Handler tela=new Handler(Looper.getMainLooper());
    private Visual v; private Luz luz; private TextView numero; private Button tocar;
    private AudioTrack clique; private int atraso; private boolean tocando;
    private final Runnable apaga=() -> luz.acender(false), acende=() -> {luz.acender(true); this.tela.postDelayed(this.apaga,90);};
    private final Runnable ciclo=new Runnable(){public void run(){
        tela.postDelayed(this,1000);
        try{clique.stop(); clique.reloadStaticData(); clique.play();}catch(IllegalStateException e){parar(); return;}
        tela.postDelayed(acende,atraso);
    }};

    private final class Luz extends View {
        private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG); private boolean acesa;
        Luz(){super(Som.this);}
        void acender(boolean sim){acesa=sim; invalidate();}
        @Override protected void onDraw(Canvas c){
            float x=getWidth()/2f, y=getHeight()/2f, r=Math.min(x,y)*.72f;
            p.setStyle(Paint.Style.FILL); p.setColor(acesa?Visual.CLARO:0x1affffff); c.drawCircle(x,y,r,p);
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(v.dp(3)); p.setColor(Visual.AZUL); c.drawCircle(x,y,r+v.dp(8),p);
        }
    }

    @Override public void onCreate(Bundle b){
        super.onCreate(b); v=new Visual(this); LinearLayout p=v.pagina();
        LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); p.addView(topo);
        v.icone(topo,R.drawable.i_volume,Visual.CLARO,30);
        v.texto(topo,Fala.t("Testar o som","Test the sound"),26,Visual.CLARO,false).setPadding(v.dp(12),0,0,0);
        topo.addView(new Space(this),new LinearLayout.LayoutParams(0,1,1));
        v.pequeno(topo,R.drawable.i_bluetooth,Fala.t("Conectar fone","Connect headphones"),x -> startActivity(new Intent(Settings.ACTION_BLUETOOTH_SETTINGS)));
        v.pequeno(topo,R.drawable.i_sair,Fala.t("Sair","Exit"),x -> finish());
        luz=new Luz(); luz.setMinimumHeight(v.dp(150)); p.addView(luz,new LinearLayout.LayoutParams(-1,0,1));
        numero=meio(p,26,Visual.CLARO);
        meio(p,16,Visual.CINZA).setText(Fala.t("Mova a barra até o clique e o clarão baterem juntos. Fone sem fio costuma atrasar; para jogar, com fio é melhor.","Move the slider until the click and the flash happen together. Wireless headphones usually lag; for games, wired is better."));
        SeekBar s=new SeekBar(this); s.setMax(50); s.setContentDescription(Fala.t("Atraso do som: ","Sound delay: "));
        s.setProgressTintList(android.content.res.ColorStateList.valueOf(Visual.AZUL)); s.setThumbTintList(android.content.res.ColorStateList.valueOf(Visual.CLARO));
        s.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            public void onProgressChanged(SeekBar q,int n,boolean dono){atraso=n*10; mostrar();}
            public void onStartTrackingTouch(SeekBar q){}
            public void onStopTrackingTouch(SeekBar q){}
        });
        p.addView(s,new LinearLayout.LayoutParams(-1,v.dp(48)));
        LinearLayout f=v.caixa(false); f.setPadding(0,v.dp(8),0,0); p.addView(f);
        botao(f,0x1affffff,Visual.CLARO,Fala.t("Só esquerdo","Left only"),x -> tocar(1,0));
        tocar=botao(f,Visual.CLARO,Visual.FUNDO,Fala.t("Começar","Start"),x -> {if(tocando)parar(); else tocar(1,1);});
        botao(f,0x1affffff,Visual.CLARO,Fala.t("Só direito","Right only"),x -> tocar(0,1));
        mostrar();
    }
    private TextView meio(LinearLayout p,int letra,int cor){TextView t=v.texto(p,"",letra,cor,false); t.getLayoutParams().width=-1; t.setGravity(Gravity.CENTER); t.setPadding(0,v.dp(2),0,v.dp(4)); return t;}
    private Button botao(LinearLayout l,int cor,int letra,String s,View.OnClickListener o){
        Button b=v.botao(l,cor,letra,52); v.rotulo(b,R.drawable.i_volume,s); b.setOnClickListener(o);
        LinearLayout.LayoutParams lp=(LinearLayout.LayoutParams)b.getLayoutParams(); lp.width=0; lp.weight=1; return b;
    }
    private void mostrar(){numero.setText(Fala.t("Atraso do som: ","Sound delay: ")+atraso+" ms");}
    private void tocar(int esquerdo,int direito){
        parar();
        short[] a=new short[TAXA/25*2]; // 40 ms em dois canais
        for(int i=0;i<a.length/2;i++){
            double n=Math.sin(2*Math.PI*1000*i/TAXA)*Math.exp(-i/(TAXA*.008))*22_000;
            a[i*2]=(short)(n*esquerdo); a[i*2+1]=(short)(n*direito);
        }
        try{
            clique=new AudioTrack.Builder().setTransferMode(AudioTrack.MODE_STATIC).setBufferSizeInBytes(a.length*2)
                .setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build())
                .setAudioFormat(new AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(TAXA).setChannelMask(AudioFormat.CHANNEL_OUT_STEREO).build()).build();
            if(clique.write(a,0,a.length)!=a.length)throw new IllegalStateException();
        }catch(UnsupportedOperationException|IllegalStateException|IllegalArgumentException e){parar(); v.aviso(Fala.t("O Android não tocou o som.","Android could not play the sound.")); return;}
        tocando=true; v.rotulo(tocar,R.drawable.i_parar,Fala.t("Parar","Stop")); tela.post(ciclo);
    }
    private void parar(){
        tocando=false; tela.removeCallbacksAndMessages(null); luz.acender(false);
        if(clique!=null){clique.release(); clique=null;}
        v.rotulo(tocar,R.drawable.i_volume,Fala.t("Começar","Start"));
    }
    @Override protected void onStop(){parar(); super.onStop();}
}
