package org.portalmcp.painel;

import android.app.*;
import android.content.*;
import android.graphics.*;
import android.hardware.*;
import android.hardware.usb.*;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.util.concurrent.*;

/**
 * Sente o que o controle tem alem dos botoes: vibracao, gatilhos com resistencia e sensor de movimento.
 * Nada e gravado. O efeito do gatilho e desligado sempre no fim, antes de devolver o controle ao Android.
 */
public final class Testar extends Activity implements SensorEventListener {
    private static final String PEDIDO="org.portalmcp.painel.USB_TESTE";
    private static final int SONY=0x054c, DUALSENSE=0x0ce6, SEGUNDOS=10;
    private final String CONVITE=Fala.t("Toque num teste. A vibração e o movimento funcionam com os botões ligados.","Tap a test. Rumble and motion work while the buttons stay on.");
    private final ExecutorService fundo=Executors.newSingleThreadExecutor();
    private final Handler tela=new Handler(Looper.getMainLooper());
    private Visual v; private TextView recado; private Mostrador mostrador; private View[] gatilhos; private int escolhido;
    private volatile boolean sair, parar; private boolean ocupado; private int[] efeito;
    private final java.util.List<SensorManager> sensores=new java.util.ArrayList<>();
    private final BroadcastReceiver resposta=new BroadcastReceiver(){
        @Override public void onReceive(Context c,Intent i){
            UsbDevice d=achar();
            if(d!=null&&efeito!=null&&getSystemService(UsbManager.class).hasPermission(d))sentir(d,efeito);
            else recado.setText(Fala.t("Sem permissão o app não fala com os gatilhos. Nada mudou.","Without permission the app cannot reach the triggers. Nothing changed."));
        }
    };

    @Override public void onCreate(Bundle b){
        super.onCreate(b); v=new Visual(this); LinearLayout p=v.pagina();
        LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); p.addView(topo);
        v.voltar(topo);
        v.icone(topo,R.drawable.i_vibrar,Visual.CLARO,30);
        v.texto(topo,Fala.t("Vibração e gatilhos","Rumble and triggers"),26,Visual.CLARO,false).setPadding(v.dp(12),0,0,0);
        topo.addView(new Space(this),new LinearLayout.LayoutParams(0,1,1));
        mostrador=new Mostrador(this); p.addView(mostrador,new LinearLayout.LayoutParams(-1,0,1)); mostrador.setMinimumHeight(v.dp(200));
        recado=v.texto(p,CONVITE,17,Visual.CLARO,false); recado.getLayoutParams().width=-1; recado.setGravity(Gravity.CENTER); recado.setPadding(0,v.dp(4),0,v.dp(6));
        LinearLayout f=v.caixa(false); f.setPadding(0,v.dp(4),0,0); p.addView(f);
        carta(f,0,R.drawable.i_vibrar_fraco,Fala.t("Vibrar fraco","Light rumble"),x -> vibrar(x,70)); carta(f,12,R.drawable.i_vibrar_forte,Fala.t("Vibrar forte","Strong rumble"),x -> vibrar(x,255));
        // Modos do DualSense: 1 resiste a partir de um ponto, 2 trava e solta como uma arma, 6 pulsa.
        gatilhos=new View[]{carta(f,34,ICONES[0],NOMES[0],x -> pedir(0,1,0,255)),carta(f,12,ICONES[1],NOMES[1],x -> pedir(1,2,0x40,0xa0,255)),carta(f,12,ICONES[2],NOMES[2],x -> pedir(2,6,12,200,40))};
        registerReceiver(resposta,new IntentFilter(PEDIDO),Context.RECEIVER_NOT_EXPORTED);
    }
    private static final int[] ICONES={R.drawable.i_gatilho,R.drawable.i_alvo,R.drawable.i_pulsa};
    private final String[] NOMES={Fala.t("Gatilho duro","Stiff trigger"),Fala.t("Gatilho de arma","Gun trigger"),Fala.t("Gatilho pulsando","Pulsing trigger")};
    /** Desenho a esquerda e nome ao lado. O espaco maior separa vibracao de gatilho. */
    private View carta(LinearLayout fila,int antes,int icone,String nome,View.OnClickListener o){
        LinearLayout c=v.caixa(false); c.setGravity(Gravity.CENTER_VERTICAL); c.setPadding(v.dp(18),v.dp(8),v.dp(10),v.dp(8)); c.setMinimumHeight(v.dp(76));
        v.icone(c,icone,0xff8fc7ff,32); TextView n=v.texto(c,nome,16,Visual.CLARO,true); n.setPadding(v.dp(14),0,0,0); n.setMaxLines(2);
        LinearLayout.LayoutParams resto=(LinearLayout.LayoutParams)n.getLayoutParams(); resto.width=0; resto.weight=1;
        c.setOnClickListener(o); c.setFilterTouchesWhenObscured(true); v.destaque(c); pintar(c,false,icone,nome);
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,1); lp.leftMargin=v.dp(antes); fila.addView(c,lp); return c;
    }
    /** Acesa em azul enquanto o teste dela roda. */
    private void pintar(View c,boolean acesa,int icone,String nome){
        c.setBackground(v.tocavel(acesa?Visual.CARTAO_ATIVO:Visual.CARTAO,20)); c.setContentDescription(nome);
        ((ImageView)((ViewGroup)c).getChildAt(0)).setColorFilter(acesa?Visual.CLARO:0xff8fc7ff);
        ((ImageView)((ViewGroup)c).getChildAt(0)).setImageResource(icone); ((TextView)((ViewGroup)c).getChildAt(1)).setText(nome);
    }
    @Override public boolean dispatchGenericMotionEvent(MotionEvent e){
        // So mostra. O evento segue para o Android, que usa o direcional para andar entre os botoes.
        if(mostrador!=null&&!ocupado&&e.isFromSource(InputDevice.SOURCE_JOYSTICK)){mostrador.ler(e); mostrador.testados.clear();}
        return super.dispatchGenericMotionEvent(e);
    }

    private java.util.List<InputDevice> controles(){
        java.util.List<InputDevice> l=new java.util.ArrayList<>();
        for(int id:InputDevice.getDeviceIds()){InputDevice d=InputDevice.getDevice(id); if(d!=null&&d.getVendorId()==SONY&&d.getProductId()==DUALSENSE)l.add(d);}
        return l;
    }
    private void vibrar(View carta,int forca){
        if(ocupado)return; // com o gatilho em teste o controle esta preso conosco e o Android nao o mostra
        for(InputDevice d:controles()){
            int[] ids=d.getVibratorManager().getVibratorIds(); if(ids.length==0)continue;
            for(int id:ids)d.getVibratorManager().getVibrator(id).vibrate(VibrationEffect.createOneShot(900,forca));
            int icone=forca>200?R.drawable.i_vibrar_forte:R.drawable.i_vibrar_fraco; String nome=carta.getContentDescription().toString();
            mostrador.vibrar(forca); pintar(carta,true,icone,nome); tela.removeCallbacksAndMessages(carta); tela.postDelayed(() -> pintar(carta,false,icone,nome),carta,900);
            recado.setText(forca>200?Fala.t("Vibração forte, dos dois lados.","Strong rumble, both sides."):Fala.t("Vibração fraca. Se não sentir, tente a forte.","Light rumble. If you cannot feel it, try the strong one.")); return;
        }
        recado.setText(Fala.t("O Android não mostrou a vibração. Deixe o USB Hub em DualSense.","Android did not expose vibration. Set USB Hub to DualSense."));
    }

    private UsbDevice achar(){
        for(UsbDevice d:getSystemService(UsbManager.class).getDeviceList().values())if(d.getVendorId()==SONY&&d.getProductId()==DUALSENSE)return d;
        return null;
    }
    private void pedir(int qual,int... modo){
        if(ocupado){parar=true;return;}
        escolhido=qual;
        UsbDevice d=achar(); if(d==null){recado.setText(Fala.t("Não achei o controle. Deixe o USB Hub em DualSense.","Controller not found. Set USB Hub to DualSense."));return;}
        efeito=modo; UsbManager m=getSystemService(UsbManager.class);
        if(m.hasPermission(d))sentir(d,modo);
        else m.requestPermission(d,PendingIntent.getBroadcast(this,1,new Intent(PEDIDO).setPackage(getPackageName()),PendingIntent.FLAG_MUTABLE));
    }
    private void sentir(UsbDevice d,int[] modo){
        if(ocupado||sair)return;
        ocupado=true; parar=false; mostrador.soltarTudo();
        for(int i=0;i<3;i++)if(i==escolhido)pintar(gatilhos[i],true,R.drawable.i_parar,Fala.t("Parar","Stop")); else {gatilhos[i].setEnabled(false); gatilhos[i].setAlpha(.45f);}
        fundo.execute(() -> {
            String fim;
            try{segurar(d,modo); fim=Fala.t("Gatilhos soltos de novo. ","Triggers are back to normal. ")+CONVITE;}catch(RuntimeException|java.io.IOException e){fim=e.getMessage()==null?e.getClass().getSimpleName():e.getMessage();}
            String texto=fim;
            tela.post(() -> {
                ocupado=false; if(isDestroyed())return;
                recado.setText(texto); mostrador.l2=mostrador.r2=0; mostrador.invalidate();
                for(int i=0;i<3;i++){pintar(gatilhos[i],false,ICONES[i],NOMES[i]); gatilhos[i].setEnabled(true); gatilhos[i].setAlpha(1);}
            });
        });
    }
    private void segurar(UsbDevice d,int[] modo) throws java.io.IOException {
        UsbInterface hid=null; UsbEndpoint le=null,manda=null;
        for(int i=0;i<d.getInterfaceCount();i++)if(d.getInterface(i).getInterfaceClass()==UsbConstants.USB_CLASS_HID)hid=d.getInterface(i);
        if(hid!=null)for(int i=0;i<hid.getEndpointCount();i++){UsbEndpoint e=hid.getEndpoint(i); if(e.getDirection()==UsbConstants.USB_DIR_IN)le=e; else manda=e;}
        UsbDeviceConnection c=le==null||manda==null?null:getSystemService(UsbManager.class).openDevice(d);
        if(c==null)throw new java.io.IOException(Fala.t("O Android não abriu o controle.","Android could not open the controller."));
        try{
            if(!c.claimInterface(hid,true))throw new java.io.IOException(Fala.t("O Android não liberou o controle.","Android did not release the controller."));
            try{
                gatilho(c,manda,modo);
                long ate=SystemClock.elapsedRealtime()+SEGUNDOS*1000; byte[] r=new byte[64]; long falta=-1;
                while(!sair&&!parar){
                    long resta=(ate-SystemClock.elapsedRealtime()+999)/1000; if(resta<=0)break;
                    if(resta!=falta){falta=resta; tela.post(() -> recado.setText(Fala.t("Aperte L2 e R2 devagar. Os outros botões voltam em ","Press L2 and R2 slowly. The other buttons come back in ")+resta+" s."));}
                    if(c.bulkTransfer(le,r,r.length,200)>6&&r[0]==1){float e=(r[5]&255)/255f,f=(r[6]&255)/255f; tela.post(() -> {mostrador.l2=e; mostrador.r2=f; mostrador.invalidate();});}
                }
            }finally{soltar(c,manda);}
        }finally{c.releaseInterface(hid); c.close();}
    }
    /** Modo 5 = sem efeito. Insiste, porque uma falha aqui deixaria o gatilho duro. */
    private static void soltar(UsbDeviceConnection c,UsbEndpoint e) throws java.io.IOException {
        for(int i=0;i<4;i++){
            try{gatilho(c,e,5); return;}catch(java.io.IOException erro){SystemClock.sleep(120);}
        }
        throw new java.io.IOException(Fala.t("Os gatilhos podem ter ficado duros. Reinicie o Portal.","The triggers may still be stiff. Restart the Portal."));
    }
    /** Relatorio de saida 0x02. So os bits dos dois gatilhos ficam ligados: luz, som e vibracao nao mudam. */
    private static void gatilho(UsbDeviceConnection c,UsbEndpoint e,int... modo) throws java.io.IOException {
        byte[] b=new byte[48]; b[0]=2; b[1]=0x04|0x08;
        for(int i=0;i<modo.length;i++){b[11+i]=(byte)modo[i]; b[22+i]=(byte)modo[i];}
        if(c.bulkTransfer(e,b,b.length,1000)!=b.length)throw new java.io.IOException(Fala.t("O controle não aceitou o teste do gatilho.","The controller rejected the trigger test."));
    }

    // O teste de gatilho tira o controle do Android por instantes; na volta ele e outro aparelho e o sensor antigo fica mudo.
    private final android.hardware.input.InputManager.InputDeviceListener chegada=new android.hardware.input.InputManager.InputDeviceListener(){
        @Override public void onInputDeviceAdded(int id){ligarSensores();}
        @Override public void onInputDeviceRemoved(int id){}
        @Override public void onInputDeviceChanged(int id){}
    };
    private void desligarSensores(){for(SensorManager s:sensores)s.unregisterListener(this); sensores.clear();}
    @Override protected void onResume(){
        super.onResume(); getSystemService(android.hardware.input.InputManager.class).registerInputDeviceListener(chegada,tela); ligarSensores();
    }
    private void ligarSensores(){
        desligarSensores();
        for(InputDevice d:controles()){
            SensorManager s=d.getSensorManager(); Sensor a=s.getDefaultSensor(Sensor.TYPE_ACCELEROMETER), g=s.getDefaultSensor(Sensor.TYPE_GYROSCOPE);
            if(a==null&&g==null)continue;
            if(a!=null)s.registerListener(this,a,SensorManager.SENSOR_DELAY_GAME); if(g!=null)s.registerListener(this,g,SensorManager.SENSOR_DELAY_GAME);
            sensores.add(s);
        }
        mostrador.tem=!sensores.isEmpty();
    }
    @Override protected void onPause(){getSystemService(android.hardware.input.InputManager.class).unregisterInputDeviceListener(chegada); desligarSensores(); super.onPause();}
    @Override public void onSensorChanged(SensorEvent e){
        float[] m=e.values;
        if(e.sensor.getType()==Sensor.TYPE_GYROSCOPE)mostrador.giro=(float)Math.toDegrees(Math.sqrt(m[0]*m[0]+m[1]*m[1]+m[2]*m[2]));
        else {mostrador.ax+=(m[0]-mostrador.ax)*.2f; mostrador.az+=(m[2]-mostrador.az)*.2f; mostrador.ay+=(m[1]-mostrador.ay)*.2f; mostrador.leu=true;}
        mostrador.invalidate();
    }
    @Override public void onAccuracyChanged(Sensor s,int n){}
    @Override protected void onStop(){sair=true; super.onStop(); if(!isFinishing())finish();}
    @Override protected void onDestroy(){unregisterReceiver(resposta); fundo.shutdown(); super.onDestroy();}

    /** O Portal desenhado: treme com a vibracao, os gatilhos enchem e a telinha vira um nivel de bolha. */
    private static final class Mostrador extends Console {
        private static final int TREMOR=900;
        float ax,ay,az,giro; boolean tem,leu; private long inicio=-TREMOR; private float forca;
        Mostrador(Context c){super(c); setContentDescription(Fala.t("Movimento do Portal e força dos gatilhos","Portal motion and trigger pressure"));}
        void vibrar(int n){inicio=SystemClock.uptimeMillis(); forca=n/255f; invalidate();}
        @Override protected void onDraw(Canvas c){
            float n=(SystemClock.uptimeMillis()-inicio)/(float)TREMOR; boolean treme=n<1;
            c.save(); if(treme)c.translate((float)Math.sin(n*150)*(.25f+.75f*forca)*u*.9f,0);
            super.onDraw(c); c.restore();
            if(!treme)return;
            // Ondas saindo das duas pegas: mais e mais largas na forte.
            t.setStyle(Paint.Style.STROKE); t.setStrokeCap(Paint.Cap.ROUND);
            for(int k=0,q2=forca>.5f?4:2;k<q2;k++){
                float fase=(n*3+k/(float)q2)%1, r=(11+fase*13)*u; t.setStrokeWidth((.5f+.7f*forca)*u);
                t.setColor((Math.round(220*(1-fase)*Math.min(1,(1-n)*4))<<24)|(Visual.AZUL&0xffffff));
                for(int s=-1;s<=1;s+=2){q.set(cx+s*53*u-r,cy+14*u-r,cx+s*53*u+r,cy+14*u+r); c.drawArc(q,s>0?-38:142,76,false,t);}
            }
            t.setStrokeCap(Paint.Cap.BUTT); postInvalidateOnAnimation();
        }
        private void letra(Canvas c,String s,float x,float y,float tamanho,int cor,boolean fina){
            t.setStyle(Paint.Style.FILL); t.setColor(cor); t.setTextAlign(Paint.Align.CENTER); t.setTextSize(tamanho*u);
            t.setTypeface(fina?Typeface.create("sans-serif-light",Typeface.NORMAL):Typeface.DEFAULT); c.drawText(s,x,y,t);
        }
        @Override void vidro(Canvas c){
            for(int s=-1;s<=1;s+=2){
                float f=s<0?l2:r2,X=cx+s*24.5f*u;
                letra(c,s<0?"L2":"R2",X,cy-7*u,2.6f,Visual.CINZA,false); letra(c,Math.round(Math.min(1,f)*100)+"%",X,cy+.5f*u,7,Color.WHITE,true);
                t.setColor(0x33ffffff); q.set(X-7.5f*u,cy+4*u,X+7.5f*u,cy+5.2f*u); c.drawRoundRect(q,.6f*u,.6f*u,t);
                t.setColor(Visual.AZUL); q.right=q.left+15*u*Math.min(1,f); if(f>.02f)c.drawRoundRect(q,.6f*u,.6f*u,t);
            }
            float Y=cy-3.5f*u,r=11.5f*u,b=2.5f*u;
            t.setStyle(Paint.Style.FILL); t.setColor(0x14ffffff); c.drawCircle(cx,Y,r,t);
            t.setStyle(Paint.Style.STROKE); t.setStrokeWidth(.2f*u); t.setColor(0x88ffffff); c.drawCircle(cx,Y,r,t);
            t.setColor(0x33ffffff); c.drawLine(cx-r,Y,cx+r,Y,t); c.drawLine(cx,Y-r,cx,Y+r,t); c.drawCircle(cx,Y,b*1.35f,t);
            float h=ax/9.81f,w=az/9.81f,m=(float)Math.hypot(h,w); if(m>1){h/=m;w/=m;}
            if(leu){
                int cor=m<.3f?0xff35d39a:Visual.AZUL; t.setStyle(Paint.Style.FILL); float x=cx-h*(r-b),y=Y-w*(r-b);
                t.setColor(cor&0x40ffffff); c.drawCircle(x,y,b*1.5f,t); t.setColor(cor); c.drawCircle(x,y,b,t);
            }
            letra(c,!tem?Fala.t("Sensor de movimento não apareceu","Motion sensor not found"):leu?Fala.t("Movimento  ","Motion  ")+Math.round(giro)+"°/s":Fala.t("Esperando o sensor","Waiting for the sensor"),cx,cy+13*u,2.6f,Visual.CINZA,false);
        }
    }
}
