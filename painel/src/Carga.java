package org.portalmcp.painel;

import android.app.Activity;
import android.content.*;
import android.graphics.*;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.util.*;

/** Quantos watts entram ou saem da bateria agora, e quantas vezes o carregador caiu enquanto o dono mexe no cabo. So le. */
public final class Carga extends Activity {
    private static final int PONTOS=90;
    private final Handler relogio=new Handler(Looper.getMainLooper()); private final ArrayDeque<Float> watts=new ArrayDeque<>();
    private Visual v; private TextView agora,sentido,quedas,resto; private Linha linha; private int caiu; private boolean fonte,entra; private double soma; private int contas;
    private final Runnable ciclo=new Runnable(){public void run(){medir(); relogio.postDelayed(this,1000);}};
    private final BroadcastReceiver cabo=new BroadcastReceiver(){@Override public void onReceive(Context c,Intent i){
        if(Intent.ACTION_POWER_DISCONNECTED.equals(i.getAction()))caiu++;
        medir();
    }};

    @Override public void onCreate(Bundle b){
        super.onCreate(b); getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); v=new Visual(this); LinearLayout p=v.pagina();
        LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); p.addView(topo);
        v.voltar(topo); v.icone(topo,R.drawable.i_bateria,Visual.CLARO,30);
        v.texto(topo,Fala.t("Bateria e cabo","Battery and cable"),26,Visual.CLARO,false).setPadding(v.dp(12),0,0,0);
        topo.addView(new Space(this),new LinearLayout.LayoutParams(0,1,1));
        v.pequeno(topo,R.drawable.i_recomecar,Fala.t("Recomeçar","Start over"),x -> zerar());
        v.pequeno(topo,R.drawable.i_bateria,Fala.t("Gasto por app","Usage by app"),x -> {
            try{startActivity(new Intent(Intent.ACTION_POWER_USAGE_SUMMARY));}catch(ActivityNotFoundException e){v.aviso(Fala.t("O Portal não tem essa tela.","This Portal does not have that screen."));}
        });
        LinearLayout f=v.caixa(false); LinearLayout.LayoutParams lf=new LinearLayout.LayoutParams(-1,0,1); lf.topMargin=v.dp(14); p.addView(f,lf);
        LinearLayout a=cartao(f,1,0); a.setGravity(Gravity.CENTER_VERTICAL);
        sentido=v.texto(a,"",16,Visual.CINZA,false); agora=v.texto(a,"",52,Visual.CLARO,false); agora.setTypeface(Typeface.create("sans-serif-light",Typeface.NORMAL));
        quedas=v.texto(a,"",20,Visual.CLARO,false); quedas.setPadding(0,v.dp(14),0,v.dp(6)); resto=v.texto(a,"",15,Visual.CINZA,false);
        LinearLayout g=cartao(f,1.5f,12); linha=new Linha(this); linha.setMinimumHeight(v.dp(160)); g.addView(linha,new LinearLayout.LayoutParams(-1,-1));
        TextView dica=v.texto(p,Fala.t("Ligue o carregador e mexa no cabo devagar. Se ele falhar, aparece aqui.","Plug in the charger and move the cable gently. If it drops, it shows here."),16,Visual.CLARO,false);
        dica.getLayoutParams().width=-1; dica.setGravity(Gravity.CENTER); dica.setPadding(0,v.dp(14),0,v.dp(6));
    }
    private LinearLayout cartao(LinearLayout pai,float peso,int antes){
        LinearLayout c=v.caixa(true); c.setBackground(v.cartao()); c.setPadding(v.dp(26),v.dp(18),v.dp(26),v.dp(18));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,peso); lp.leftMargin=v.dp(antes); pai.addView(c,lp); return c;
    }
    private void zerar(){caiu=contas=0; soma=0; watts.clear(); medir();}
    private void medir(){
        Intent i=registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED)); if(i==null)return;
        int corrente=getSystemService(BatteryManager.class).getIntProperty(BatteryManager.BATTERY_PROPERTY_CURRENT_NOW);
        boolean sabe=corrente!=Integer.MIN_VALUE, parada=corrente==0;
        fonte=i.getIntExtra("plugged",0)!=0;
        // O Android manda positivo ao entrar, mas ha aparelho ao contrario. Fora da tomada so pode estar saindo: isso ensina o sinal.
        SharedPreferences p=getSharedPreferences("bateria",0);
        if(!fonte&&sabe&&!parada&&p.getInt("sinalSaida",0)!=Integer.signum(corrente))p.edit().putInt("sinalSaida",Integer.signum(corrente)).apply();
        int saida=p.getInt("sinalSaida",-1); boolean agoraEntra=fonte&&sabe&&Integer.signum(corrente)!=saida;
        if(agoraEntra!=entra){entra=agoraEntra; watts.clear(); soma=0; contas=0;} // entrar e sair nao se misturam na media
        if(sabe){
            float w=(float)(Math.abs((double)corrente)/1e6*i.getIntExtra("voltage",0)/1000); watts.add(w); if(watts.size()>PONTOS)watts.remove(); soma+=w; contas++;
            agora.setText(String.format(Locale.getDefault(),"%.1f W",w));
        }else agora.setText("?");
        sentido.setText(!sabe?Fala.t("O Android não informa a corrente.","Android does not report the current."):parada?Fala.t("Bateria parada","Battery is idle"):entra?Fala.t("Entra na bateria","Going into the battery"):fonte?Fala.t("Sai da bateria, mesmo ligado: o carregador é fraco","Leaving the battery even while plugged in: weak charger"):Fala.t("Sai da bateria","Leaving the battery"));
        quedas.setText(caiu==0&&!fonte?Fala.t("Carregador desligado","Charger not connected"):caiu==0?Fala.t("O carregador não caiu","The charger has not dropped"):Fala.t("Quedas do carregador: ","Charger drops: ")+caiu); quedas.setTextColor(caiu==0?Visual.CLARO:Visual.AMBAR);
        int ciclos=i.getIntExtra("android.os.extra.CYCLE_COUNT",-1);
        resto.setText((contas==0?"":Fala.t("Média: ","Average: ")+String.format(Locale.getDefault(),"%.1f W",soma/contas)+"\n")
            +i.getIntExtra("level",0)*100/Math.max(1,i.getIntExtra("scale",100))+"%   "+i.getIntExtra("temperature",0)/10+" °C"+(ciclos>0?"\n"+Fala.t("Ciclos de carga: ","Charge cycles: ")+ciclos:""));
        linha.invalidate();
    }
    @Override protected void onStart(){
        super.onStart(); IntentFilter f=new IntentFilter(Intent.ACTION_POWER_DISCONNECTED); f.addAction(Intent.ACTION_POWER_CONNECTED);
        registerReceiver(cabo,f,Context.RECEIVER_NOT_EXPORTED); relogio.post(ciclo);
    }
    @Override protected void onStop(){relogio.removeCallbacks(ciclo); unregisterReceiver(cabo); super.onStop();}

    private final class Linha extends View {
        private final Paint t=new Paint(Paint.ANTI_ALIAS_FLAG); private final Path p=new Path(), area=new Path();
        Linha(Context c){super(c); setContentDescription(Fala.t("Bateria e cabo","Battery and cable"));}
        @Override protected void onDraw(Canvas c){
            float max=5; for(float w:watts)max=Math.max(max,w); max=(float)Math.ceil(max/5)*5;
            float e=v.dp(44),h=getHeight()-v.dp(8),topo=v.dp(10),larg=getWidth()-e;
            t.setTextSize(v.dp(13)); t.setTextAlign(Paint.Align.RIGHT);
            for(int n=0;n<3;n++){float y=topo+(h-topo)*n/2; t.setStyle(Paint.Style.FILL); t.setColor(0x1fffffff); c.drawRect(e,y,getWidth(),y+v.dp(1),t); t.setColor(Visual.CINZA); c.drawText(String.format(Locale.getDefault(),"%.1f W",max*(2-n)/2),e-v.dp(8),y+v.dp(5),t);}
            if(watts.size()<2)return;
            p.reset(); int n=PONTOS-watts.size(); boolean novo=true; float x=0, inicio=e+larg*n/(PONTOS-1f); int cor=entra?0xff35d39a:Visual.AZUL;
            for(float w:watts){x=e+larg*(n++)/(PONTOS-1f); float y=topo+(h-topo)*(1-w/max); if(novo)p.moveTo(x,y); else p.lineTo(x,y); novo=false;}
            area.set(p); area.lineTo(x,h); area.lineTo(inicio,h); area.close();
            t.setStyle(Paint.Style.FILL); t.setColor(Color.WHITE); t.setShader(new LinearGradient(0,topo,0,h,(cor&0xffffff)|0x66000000,cor&0xffffff,Shader.TileMode.CLAMP)); c.drawPath(area,t); t.setShader(null);
            t.setStyle(Paint.Style.STROKE); t.setStrokeWidth(v.dp(3)); t.setStrokeJoin(Paint.Join.ROUND); t.setColor(cor); c.drawPath(p,t);
        }
    }
}
