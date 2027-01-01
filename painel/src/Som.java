package org.portalmcp.painel;

import android.app.Activity;
import android.content.Intent;
import android.graphics.*;
import android.media.*;
import android.os.*;
import android.provider.Settings;
import android.view.*;
import android.widget.*;

/**
 * Um clique e um clarao por segundo: o dono move a barra ate baterem juntos, e o numero e o atraso do som.
 * Os lados usam um som longo e agudo, que o ouvido localiza melhor que um clique. "Estereo?" toca dois apitos, o segundo
 * invertido num dos lados: se o aparelho somar os dois lados, ele se anula e some.
 */
public final class Som extends Activity {
    private static final int TAXA=48_000, CLIQUE=0, ESQUERDO=1, DIREITO=2, ESTEREO=3;
    private final Handler tela=new Handler(Looper.getMainLooper());
    private Visual v; private Luz luz; private TextView numero, dica; private SeekBar barra; private final Button[] botoes=new Button[4]; private int modo=CLIQUE;
    private AudioTrack clique; private int atraso; private boolean tocando;
    private final Runnable apaga=() -> luz.acender(false), acende=() -> {luz.acender(true); this.tela.postDelayed(this.apaga,this.modo==CLIQUE?90:600);};
    private final Runnable ciclo=new Runnable(){public void run(){
        tela.postDelayed(this,1000);
        try{clique.stop(); clique.reloadStaticData(); clique.play();}catch(IllegalStateException e){parar(); return;}
        tela.postDelayed(acende,modo==CLIQUE?atraso:0);
    }};

    /** O Portal com o clarao no meio da tela e as ondas do lado que tem que tocar. */
    private final class Luz extends Console {
        private boolean acesa;
        Luz(){super(Som.this); setContentDescription(Fala.t("Testar o som","Test the sound"));}
        void acender(boolean sim){acesa=sim; invalidate();}
        @Override void vidro(Canvas c){
            float Y=cy-1.5f*u, r=8*u;
            if(modo==CLIQUE){
                t.setStyle(Paint.Style.FILL); t.setColor(acesa?Visual.CLARO:0x1affffff); c.drawCircle(cx,Y,r,t);
                t.setStyle(Paint.Style.STROKE); t.setStrokeWidth(.4f*u); t.setColor(Visual.AZUL); c.drawCircle(cx,Y,r+1.4f*u,t);
            }else{
                t.setStyle(Paint.Style.FILL); t.setColor(0x33ffffff); c.drawRoundRect(cx-.15f*u,Y-11*u,cx+.15f*u,Y+11*u,.1f*u,.1f*u,t);
            }
            t.setStyle(Paint.Style.STROKE); t.setStrokeCap(Paint.Cap.ROUND); t.setStrokeWidth(1.1f*u);
            for(int s=-1;s<=1;s+=2){
                boolean toca=modo!=(s<0?DIREITO:ESQUERDO);
                for(int k=0;k<3;k++){
                    float R=(4+k*4)*u, X=cx+s*17*u; t.setColor(!toca?0x1fffffff:acesa?Visual.AZUL:0x554da3ff);
                    c.drawArc(X-R,Y-R,X+R,Y+R,s>0?-40:140,80,false,t);
                }
            }
            t.setStrokeCap(Paint.Cap.BUTT);
        }
    }

    @Override public void onCreate(Bundle b){
        super.onCreate(b); v=new Visual(this); LinearLayout p=v.pagina();
        LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); p.addView(topo);
        v.voltar(topo);
        v.icone(topo,R.drawable.i_volume,Visual.CLARO,30);
        v.texto(topo,Fala.t("Testar o som","Test the sound"),26,Visual.CLARO,false).setPadding(v.dp(12),0,0,0);
        topo.addView(new Space(this),new LinearLayout.LayoutParams(0,1,1));
        v.pequeno(topo,R.drawable.i_fone,Fala.t("Conectar fone","Connect headphones"),x -> startActivity(new Intent(Settings.ACTION_BLUETOOTH_SETTINGS)));
        luz=new Luz(); luz.setMinimumHeight(v.dp(190)); p.addView(luz,new LinearLayout.LayoutParams(-1,0,1));
        numero=meio(p,26,Visual.CLARO);
        dica=meio(p,16,Visual.CINZA); dica.setMinLines(2);
        SeekBar s=barra=new SeekBar(this); s.setMax(50); s.setContentDescription(Fala.t("Atraso do som: ","Sound delay: "));
        s.setProgressTintList(android.content.res.ColorStateList.valueOf(Visual.AZUL)); s.setThumbTintList(android.content.res.ColorStateList.valueOf(Visual.CLARO));
        s.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            public void onProgressChanged(SeekBar q,int n,boolean dono){atraso=n*10; mostrar();}
            public void onStartTrackingTouch(SeekBar q){}
            public void onStopTrackingTouch(SeekBar q){}
        });
        p.addView(s,new LinearLayout.LayoutParams(-1,v.dp(48)));
        LinearLayout f=v.caixa(false); f.setPadding(0,v.dp(8),0,0); p.addView(f);
        for(int m:new int[]{ESQUERDO,CLIQUE,DIREITO,ESTEREO}){
            Button b2=v.botao(f,0x1affffff,Visual.CLARO,52); botoes[m]=b2;
            LinearLayout.LayoutParams lp=(LinearLayout.LayoutParams)b2.getLayoutParams(); lp.width=0; lp.weight=1; if(m!=ESQUERDO)lp.leftMargin=v.dp(10);
            b2.setOnClickListener(x -> {if(tocando&&modo==m)parar(); else tocar(m);});
        }
        mostrar();
    }
    private TextView meio(LinearLayout p,int letra,int cor){TextView t=v.texto(p,"",letra,cor,false); t.getLayoutParams().width=-1; t.setGravity(Gravity.CENTER); t.setPadding(0,v.dp(2),0,v.dp(4)); return t;}
    private void mostrar(){
        String[] nomes={Fala.t("Atraso","Delay"),Fala.t("Só esquerdo","Left only"),Fala.t("Só direito","Right only"),Fala.t("É estéreo?","Is it stereo?")};
        int[] icones={R.drawable.i_relogio,R.drawable.i_som_esq,R.drawable.i_volume,R.drawable.i_fone};
        for(int m=0;m<4;m++){
            boolean este=tocando&&modo==m;
            v.rotulo(botoes[m],este?R.drawable.i_parar:icones[m],nomes[m]); botoes[m].setBackground(v.tocavel(este?Visual.CARTAO_ATIVO:0x1affffff,26));
        }
        barra.setVisibility(modo==CLIQUE?View.VISIBLE:View.INVISIBLE);
        numero.setText(modo==CLIQUE?Fala.t("Atraso do som: ","Sound delay: ")+atraso+" ms":nomes[modo]);
        dica.setText(modo==CLIQUE?Fala.t("Mova a barra até o clique e o clarão baterem juntos. Fone sem fio costuma atrasar; para jogar, com fio é melhor.","Move the slider until the click and the flash happen together. Wireless headphones usually lag; for games, wired is better.")
            :modo==ESTEREO?Fala.t("São dois apitos, um agudo e um mais grave. Se ouvir só o agudo, o aparelho está juntando os dois lados.","There are two beeps, one high and one lower. If you only hear the high one, the device is merging both sides.")
            :Fala.t("O som tem que vir do lado da luz. Se vier dos dois, toque em É estéreo?","The sound must come from the side with the light. If it comes from both, tap Is it stereo?"));
        luz.invalidate();
    }
    /** Dois canais intercalados. */
    private static short[] som(int modo){
        double dura=modo==CLIQUE?.04:.6; short[] a=new short[(int)(TAXA*dura)*2]; int n=a.length/2;
        for(int i=0;i<n;i++){
            double s=i/(double)TAXA, e,d;
            if(modo==CLIQUE)e=d=Math.sin(2*Math.PI*1000*s)*Math.exp(-i/(TAXA*.008));
            else if(modo==ESTEREO){
                boolean segundo=s>=.32; double meu=segundo?s-.32:s;
                double x=meu>=.26?0:Math.sin(2*Math.PI*(segundo?1500:3000)*meu)*Math.sin(Math.PI*meu/.26);
                e=x; d=segundo?-x:x;
            }else{
                // De 2 a 6 kHz: nessa faixa o ouvido percebe o lado pela diferenca de volume.
                double x=Math.sin(2*Math.PI*(2000*s+2000*s*s/dura))*Math.min(1,Math.min(s,dura-s)/.03);
                e=modo==ESQUERDO?x:0; d=modo==DIREITO?x:0;
            }
            a[i*2]=(short)(e*20_000); a[i*2+1]=(short)(d*20_000);
        }
        return a;
    }
    private void tocar(int qual){
        parar(); modo=qual;
        short[] a=som(qual);
        try{
            clique=new AudioTrack.Builder().setTransferMode(AudioTrack.MODE_STATIC).setBufferSizeInBytes(a.length*2)
                .setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build())
                .setAudioFormat(new AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(TAXA).setChannelMask(AudioFormat.CHANNEL_OUT_STEREO).build()).build();
            if(clique.write(a,0,a.length)!=a.length)throw new IllegalStateException();
        }catch(UnsupportedOperationException|IllegalStateException|IllegalArgumentException e){parar(); v.aviso(Fala.t("O Android não tocou o som.","Android could not play the sound.")); return;}
        tocando=true; mostrar(); tela.post(ciclo);
    }
    private void parar(){
        tocando=false; tela.removeCallbacksAndMessages(null); luz.acender(false);
        if(clique!=null){clique.release(); clique=null;}
        mostrar();
    }
    @Override protected void onStop(){parar(); super.onStop();}
}
