package org.portalmcp.painel;

import android.content.Context;
import android.graphics.*;
import android.view.*;
import java.util.*;

/** O Portal com a bateria acesa na tela dele. Tambem reage aos botoes. */
final class Medidor extends Console {
    private int nivel=-1; private boolean fonte;
    Medidor(Context c){super(c);}
    void mostrar(int n,boolean f){if(n==nivel&&f==fonte)return;nivel=n;fonte=f;setContentDescription(Fala.t("Bateria em ","Battery at ")+n+"%"+(f?Fala.t(", carregando",", charging"):""));invalidate();}
    @Override void vidro(Canvas c){
        if(nivel<0)return;
        t.setStyle(Paint.Style.FILL); t.setColor(Color.WHITE); t.setTextAlign(Paint.Align.CENTER);
        t.setTypeface(Typeface.create("sans-serif-light",Typeface.NORMAL)); t.setTextSize(17*u); c.drawText(nivel+"%",cx,cy+2*u,t);
        t.setTypeface(Typeface.DEFAULT); t.setColor(Visual.CINZA); t.setTextSize(5*u); c.drawText(fonte?Fala.t("carregando","charging"):Fala.t("bateria","battery"),cx,cy+8.4f*u,t);
        t.setColor(0x33ffffff); q.set(cx-28*u,cy+11.5f*u,cx+28*u,cy+13.3f*u); c.drawRoundRect(q,u,u,t);
        t.setColor(nivel<20&&!fonte?Visual.AMBAR:Visual.AZUL); q.right=q.left+56*u*nivel/100f; c.drawRoundRect(q,u,u,t);
    }
}

/** Linha da bateria nas ultimas 24 horas. */
final class Grafico extends View {
    private final Paint t=new Paint(Paint.ANTI_ALIAS_FLAG); private final float dp; private List<long[]> dados=new ArrayList<>();
    Grafico(Context c){super(c);dp=getResources().getDisplayMetrics().density;}
    void mostrar(List<long[]> d){
        dados=d; setContentDescription(d.size()<2?Fala.t("Grafico da bateria ainda sem dados","Battery chart, no data yet"):Fala.t("Grafico da bateria, de ","Battery chart, from ")+d.get(0)[1]+Fala.t("% a ","% to ")+d.get(d.size()-1)[1]+"%"); invalidate();
    }
    @Override protected void onDraw(Canvas c){
        float e=44*dp,w=getWidth()-e-8*dp,h=getHeight()-28*dp,topo=8*dp; long agora=System.currentTimeMillis()/60_000;
        t.setTypeface(Typeface.DEFAULT); t.setTextSize(13*getResources().getDisplayMetrics().scaledDensity);
        for(int n=0;n<=100;n+=50){
            float y=topo+(h-topo)*(1-n/100f);
            t.setStyle(Paint.Style.FILL); t.setColor(Visual.CINZA); t.setTextAlign(Paint.Align.RIGHT); c.drawText(n+"%",e-8*dp,y+5*dp,t);
            t.setColor(0x1fffffff); c.drawRect(e,y,e+w,y+dp,t);
        }
        t.setColor(Visual.CINZA); t.setTextAlign(Paint.Align.LEFT); c.drawText(Fala.t("24 h atrás","24 h ago"),e,getHeight()-4*dp,t);
        t.setTextAlign(Paint.Align.RIGHT); c.drawText(Fala.t("agora","now"),e+w,getHeight()-4*dp,t);
        if(dados.size()<2){t.setTextAlign(Paint.Align.CENTER); c.drawText(Fala.t("O desenho aparece depois de alguns minutos de uso","The chart appears after a few minutes of use"),e+w/2,topo+(h-topo)*.45f,t); return;}
        t.setStrokeCap(Paint.Cap.ROUND); t.setStrokeWidth(3*dp);
        for(int i=1;i<dados.size();i++){
            long[] a=dados.get(i-1),b=dados.get(i);
            if(b[0]-a[0]>90)continue; // Portal desligado: deixa o buraco em vez de inventar uma linha
            t.setColor(b[2]==1?0xff8fc7ff:Visual.AZUL);
            c.drawLine(e+w*(1-(agora-a[0])/1440f),topo+(h-topo)*(1-a[1]/100f),e+w*(1-(agora-b[0])/1440f),topo+(h-topo)*(1-b[1]/100f),t);
        }
        long[] u=dados.get(dados.size()-1); t.setColor(Visual.CLARO);
        c.drawCircle(e+w*(1-(agora-u[0])/1440f),topo+(h-topo)*(1-u[1]/100f),4*dp,t);
    }
}

/** O Portal desenhado (arte/portal.html). Botoes afundam e soltam uma onda, gatilhos enchem e analogicos inclinam. */
class Console extends View {
    static final int[] BOTOES={android.view.KeyEvent.KEYCODE_BUTTON_A,android.view.KeyEvent.KEYCODE_BUTTON_B,android.view.KeyEvent.KEYCODE_BUTTON_X,android.view.KeyEvent.KEYCODE_BUTTON_Y,android.view.KeyEvent.KEYCODE_BUTTON_L1,android.view.KeyEvent.KEYCODE_BUTTON_R1,android.view.KeyEvent.KEYCODE_BUTTON_L2,android.view.KeyEvent.KEYCODE_BUTTON_R2,android.view.KeyEvent.KEYCODE_BUTTON_SELECT,android.view.KeyEvent.KEYCODE_BUTTON_START,android.view.KeyEvent.KEYCODE_BUTTON_THUMBL,android.view.KeyEvent.KEYCODE_BUTTON_THUMBR,android.view.KeyEvent.KEYCODE_DPAD_UP,android.view.KeyEvent.KEYCODE_DPAD_DOWN,android.view.KeyEvent.KEYCODE_DPAD_LEFT,android.view.KeyEvent.KEYCODE_DPAD_RIGHT};
    private static final int LADOS=72;
    final Paint t=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG); final RectF q=new RectF(); private final Path p=new Path();
    private final Bitmap base, tampa;
    final Set<Integer> acesos=new HashSet<>(), testados=new HashSet<>(); float x,y,z,rz,l2,r2;
    private final Map<Integer,Float> forcas=new HashMap<>(); private final Map<Integer,Long> ondas=new HashMap<>();
    private final float[] eixo=new float[4]; private final float[][] volta=new float[2][LADOS];
    float u,cx,cy; private RadialGradient brilho; private float medidaBrilho;
    Console(Context c){
        super(c); setContentDescription(Fala.t("Desenho do controle do Portal","Drawing of the Portal controls"));
        base=BitmapFactory.decodeResource(getResources(),R.drawable.portal_base); tampa=BitmapFactory.decodeResource(getResources(),R.drawable.portal_tampa);
    }
    void apertar(int k){if(acesos.add(k)){ondas.put(k,android.os.SystemClock.uptimeMillis());for(int b:BOTOES)if(b==k)testados.add(k);invalidate();}}
    void soltar(int k){if(acesos.remove(k))invalidate();}
    void soltarTudo(){acesos.clear();x=y=z=rz=l2=r2=0;invalidate();}
    void ler(MotionEvent e){
        // O Android junta varias leituras num evento so. Sem as do meio, um giro rapido vira um poligono.
        for(int i=0;i<e.getHistorySize();i++){
            girar(0,e.getHistoricalAxisValue(MotionEvent.AXIS_X,i),e.getHistoricalAxisValue(MotionEvent.AXIS_Y,i));
            girar(1,e.getHistoricalAxisValue(MotionEvent.AXIS_Z,i),e.getHistoricalAxisValue(MotionEvent.AXIS_RZ,i));
        }
        x=e.getAxisValue(MotionEvent.AXIS_X); y=e.getAxisValue(MotionEvent.AXIS_Y); z=e.getAxisValue(MotionEvent.AXIS_Z); rz=e.getAxisValue(MotionEvent.AXIS_RZ);
        girar(0,x,y); girar(1,z,rz);
        l2=Math.max(e.getAxisValue(MotionEvent.AXIS_LTRIGGER),e.getAxisValue(MotionEvent.AXIS_BRAKE));
        r2=Math.max(e.getAxisValue(MotionEvent.AXIS_RTRIGGER),e.getAxisValue(MotionEvent.AXIS_GAS));
        if(l2>.5f)testados.add(android.view.KeyEvent.KEYCODE_BUTTON_L2);
        if(r2>.5f)testados.add(android.view.KeyEvent.KEYCODE_BUTTON_R2);
        invalidate();
    }
    /** Anda um quadro da animacao; verdadeiro se ainda ha o que mexer. */
    private boolean passo(){
        boolean mexe=false;
        for(int k:BOTOES){
            float alvo=acesos.contains(k)?1:k==android.view.KeyEvent.KEYCODE_BUTTON_L2?Math.min(1,l2):k==android.view.KeyEvent.KEYCODE_BUTTON_R2?Math.min(1,r2):0, f=forca(k);
            f+=(alvo-f)*(alvo>f?.6f:.16f);
            if(Math.abs(alvo-f)<.02f)f=alvo; else mexe=true;
            if(f>0)forcas.put(k,f); else forcas.remove(k);
        }
        float[] alvo={x,y,z,rz};
        for(int n=0;n<4;n++){eixo[n]+=(alvo[n]-eixo[n])*.45f; if(Math.abs(alvo[n]-eixo[n])<.004f)eixo[n]=alvo[n]; else mexe=true;}
        long agora=android.os.SystemClock.uptimeMillis(); ondas.values().removeIf(d -> agora-d>600);
        return mexe||!ondas.isEmpty();
    }
    private float forca(int k){Float f=forcas.get(k);return f==null?0:f;}
    private static int cor(int c,float a){return (Math.round(255*Math.max(0,Math.min(1,a)))<<24)|(c&0xffffff);}
    private void onda(Canvas c,int k,float X,float Y,float r,int tom){
        Long d=ondas.get(k); if(d==null)return;
        float n=Math.min(1,(android.os.SystemClock.uptimeMillis()-d)/600f), s=1-(1-n)*(1-n);
        t.setStyle(Paint.Style.STROKE); t.setStrokeWidth((1-n)*.9f*u+.1f); t.setColor(cor(tom,.9f*(1-n))); c.drawCircle(X,Y,r+s*5.5f*u,t); t.setStyle(Paint.Style.FILL);
    }
    private void halo(Canvas c,float X,float Y,float r,int tom,float f){
        t.setStyle(Paint.Style.FILL);
        for(int n=4;n>0;n--){t.setColor(cor(tom,.13f*f)); c.drawCircle(X,Y,r+n*.65f*u*f,t);}
    }
    private void analogico(Canvas c,int s,float h,float v,int k){
        float X=cx+s*46.3f*u,Y=cy+9.8f*u,r=5*u,m=Math.min(1,(float)Math.hypot(h,v)),g=(float)Math.toDegrees(Math.atan2(v,h)),f=forca(k);
        if(m>.04f||f>0){
            halo(c,X,Y,5.9f*u,Visual.AZUL,Math.max(m,f));
            t.setStyle(Paint.Style.STROKE); t.setStrokeWidth(.75f*u); t.setColor(cor(Visual.AZUL,Math.max(m,f)));
            q.set(X-5.9f*u,Y-5.9f*u,X+5.9f*u,Y+5.9f*u); if(f>.3f)c.drawOval(q,t); else c.drawArc(q,g-45,90,false,t);
        }
        onda(c,k,X,Y,5.9f*u,Visual.AZUL);
        c.save(); c.translate(X+h*2.7f*u,Y+v*2.7f*u); c.rotate(g); c.scale(1-.16f*m,1); c.rotate(-g); c.scale(1-.1f*f,1-.1f*f);
        q.set(-r,-r,r,r); t.setStyle(Paint.Style.FILL); t.setColor(Color.WHITE); c.drawBitmap(tampa,null,q,t);
        if(f>0){t.setColor(cor(0x1f8bff,.75f*f)); c.drawCircle(0,0,3.5f*u,t);}
        c.restore();
    }
    private void seta(Canvas c,int g,int k){
        float f=forca(k); if(f==0&&!ondas.containsKey(k))return;
        float X=cx-51*u,Y=cy-8*u; c.save(); c.rotate(g,X,Y);
        halo(c,X,Y-3.6f*u,2*u,Visual.AZUL,f); onda(c,k,X,Y-3.6f*u,2*u,Visual.AZUL);
        float d=.35f*u*f; p.rewind();
        p.moveTo(X-1.8f*u,Y-5.7f*u+d); p.lineTo(X+1.8f*u,Y-5.7f*u+d); p.lineTo(X+1.8f*u,Y-2.9f*u+d); p.lineTo(X,Y-1.1f*u+d); p.lineTo(X-1.8f*u,Y-2.9f*u+d); p.close();
        t.setStyle(Paint.Style.FILL); t.setColor(cor(0x1f8bff,f)); c.drawPath(p,t);
        p.rewind(); p.moveTo(X,Y-4.9f*u+d); p.lineTo(X+.7f*u,Y-3.8f*u+d); p.lineTo(X-.7f*u,Y-3.8f*u+d); p.close(); t.setColor(cor(0xffffff,f)); c.drawPath(p,t);
        c.restore();
    }
    private void acao(Canvas c,float a,float b,int k,int forma,int tom){
        float f=forca(k); if(f==0&&!ondas.containsKey(k))return;
        float X=cx+a*u,Y=cy+b*u,s=.95f*u*(1-.12f*f);
        halo(c,X,Y,2.25f*u,tom,f); onda(c,k,X,Y,2.25f*u,tom);
        t.setStyle(Paint.Style.FILL); t.setColor(cor(tom,f)); c.drawCircle(X,Y,2.3f*u*(1-.06f*f),t);
        t.setStyle(Paint.Style.STROKE); t.setStrokeWidth(.4f*u); t.setColor(cor(0xffffff,f)); p.rewind();
        if(forma==0){p.moveTo(X-s,Y-s);p.lineTo(X+s,Y+s);p.moveTo(X+s,Y-s);p.lineTo(X-s,Y+s);}
        else if(forma==1)p.addCircle(X,Y,s*1.1f,Path.Direction.CW);
        else if(forma==2)p.addRect(X-s,Y-s,X+s,Y+s,Path.Direction.CW);
        else {p.moveTo(X,Y-s*1.2f);p.lineTo(X+s*1.15f,Y+s*.8f);p.lineTo(X-s*1.15f,Y+s*.8f);p.close();}
        c.drawPath(p,t); t.setStyle(Paint.Style.FILL);
    }
    private void pilula(Canvas c,float a,int k){
        float f=forca(k),X=cx+a*u,Y=cy-16.6f*u; if(f==0&&!ondas.containsKey(k))return;
        halo(c,X,Y,1.4f*u,Visual.AZUL,f); onda(c,k,X,Y,1.4f*u,Visual.AZUL);
        q.set(X-.8f*u,Y-1.7f*u,X+.8f*u,Y+1.7f*u); t.setStyle(Paint.Style.FILL); t.setColor(cor(0x1f8bff,f)); c.drawRoundRect(q,.8f*u,.8f*u,t);
    }
    private static final float[][] L1={{40.6f,-19},{40.6f,-23},{40.6f,-24.5f,41.5f,-25.1f,43,-25.1f},{50.5f,-25.5f,57.4f,-23.6f,60.6f,-14.6f},{60.9f,-13.6f,60,-12.6f,59,-13},{54,-19,48,-19.6f,40.6f,-19}},
        L2={{41.8f,-23.5f},{41.8f,-28},{41.8f,-29.6f,42.8f,-30.3f,44.4f,-30.3f},{51.4f,-30.3f,56.4f,-28.2f,59.5f,-22},{60.1f,-20.7f,59.3f,-19.6f,58,-19.9f},{52,-22.6f,47,-23.5f,41.8f,-23.5f}},
        PEGA={{36,-20.5f},{47,-21.5f},{54,-22,58.5f,-18.5f,60,-11},{60,0},{36,0}};
    private final Path tras=new Path();
    /** Os mesmos numeros de arte/portal.html. */
    private void forma(Path d,int s,float[][] f){
        d.rewind();
        for(float[] o:f)if(d.isEmpty())d.moveTo(cx+s*o[0]*u,cy+o[1]*u); else if(o.length==2)d.lineTo(cx+s*o[0]*u,cy+o[1]*u);
            else d.cubicTo(cx+s*o[0]*u,cy+o[1]*u,cx+s*o[2]*u,cy+o[3]*u,cx+s*o[4]*u,cy+o[5]*u);
        d.close();
    }
    /** O L1 acende inteiro. O L2 enche de baixo para cima conforme o aperto e troca o nome pela porcentagem. */
    private void gatilho(Canvas c,int s,boolean alto,int k,String nome,float curso){
        float f=forca(k), topo=alto?-30.3f:-25.3f, base=alto?-22.5f:-20.6f, Y=cy+(alto?-27.4f:-22.8f)*u;
        if(f>0){
            c.save(); forma(tras,s,alto?L1:PEGA); c.clipOutPath(tras); // so a parte que aparece: o resto fica atras
            forma(p,s,alto?L2:L1);
            for(int n=4;n>0;n--){t.setStyle(Paint.Style.STROKE); t.setStrokeWidth(n*.7f*u); t.setColor(cor(Visual.AZUL,.14f*f)); c.drawPath(p,t);}
            if(alto)c.clipRect(0,cy+(base+(topo-base)*f)*u,getWidth(),getHeight());
            t.setStyle(Paint.Style.FILL); t.setColor(cor(0x1f8bff,alto?.95f:f)); c.drawPath(p,t);
            c.restore();
        }
        onda(c,k,cx+s*48.5f*u,Y,2*u,Visual.AZUL);
        t.setStyle(Paint.Style.FILL); t.setColor(f>.45f?Color.WHITE:0xff3c475b); t.setTextAlign(Paint.Align.CENTER); t.setTextSize(2.3f*u); t.setTypeface(Typeface.DEFAULT_BOLD);
        c.drawText(curso>.02f?Math.round(Math.min(1,curso)*100)+"%":nome,cx+s*48.5f*u,Y+.8f*u,t);
    }
    /** O que aparece na telinha: um mostrador para cada analogico, com a leitura crua e o contorno do giro. */
    void vidro(Canvas c){
        for(int n=0;n<2;n++){
            float X=cx+(n==0?-26.3f:26.3f)*u,Y=cy+5.6f*u,r=6.3f*u; // r = 100%; a leitura pode passar dele nas diagonais
            float h=n==0?x:z,v=n==0?y:rz,m=(float)Math.hypot(h,v); boolean fim=completo(n);
            t.setStyle(Paint.Style.FILL); t.setColor(0x14ffffff); c.drawCircle(X,Y,r*1.18f,t);
            t.setStyle(Paint.Style.STROKE); t.setStrokeWidth(.18f*u); t.setColor(0x88ffffff); c.drawCircle(X,Y,r,t);
            t.setColor(0x22ffffff); c.drawLine(X-r,Y,X+r,Y,t); c.drawLine(X,Y-r,X,Y+r,t); c.drawCircle(X,Y,r/2,t);
            t.setColor(fim?0xff35d39a:Visual.AZUL); t.setStrokeWidth(.5f*u);
            for(int i=0;i<LADOS;i++){
                int j=(i+1)%LADOS; if(volta[n][i]==0||volta[n][j]==0)continue;
                double A=Math.PI*2*i/LADOS,B=Math.PI*2*j/LADOS;
                c.drawLine(X+(float)Math.cos(A)*volta[n][i]*r,Y+(float)Math.sin(A)*volta[n][i]*r,X+(float)Math.cos(B)*volta[n][j]*r,Y+(float)Math.sin(B)*volta[n][j]*r,t);
            }
            halo(c,X+h*r,Y+v*r,.8f*u,Visual.AZUL,Math.min(1,m)); t.setColor(Color.WHITE); c.drawCircle(X+h*r,Y+v*r,.8f*u,t);
            t.setTypeface(Typeface.DEFAULT); t.setTextAlign(Paint.Align.CENTER); t.setTextSize(2*u); t.setColor(Visual.CINZA);
            c.drawText((n==0?Fala.t("Esquerdo ","Left "):Fala.t("Direito ","Right "))+Math.round(m*100)+"%",X,Y+r*1.18f+2.6f*u,t);
        }
    }
    /** Posicao vinda direto do controle, durante a calibracao. */
    void cru(float a,float b,float c,float d){x=a;y=b;z=c;rz=d;girar(0,a,b);girar(1,c,d);invalidate();}
    private void girar(int n,float h,float v){
        float m=(float)Math.hypot(h,v); if(m<.5f)return; // perto do centro o angulo nao diz nada
        int i=Math.floorMod((int)Math.round(Math.atan2(v,h)*LADOS/(Math.PI*2)),LADOS);
        volta[n][i]=Math.max(volta[n][i],m);
    }
    boolean completo(int n){int f=0;for(float m:volta[n])if(m==0)f++;return f<=2;}
    void recomecar(){for(float[] l:volta)Arrays.fill(l,0);invalidate();}
    /** Resumo do giro: distancia media do circulo ideal e o lado mais curto. Vazio enquanto a volta nao fecha. */
    String giro(int n){
        if(!completo(n))return "";
        String[] nomes={Fala.t("direita","right"),Fala.t("baixo à direita","down right"),Fala.t("baixo","down"),Fala.t("baixo à esquerda","down left"),Fala.t("esquerda","left"),Fala.t("cima à esquerda","up left"),Fala.t("cima","up"),Fala.t("cima à direita","up right")};
        float erro=0,menor=9; int q=0,lado=0;
        for(float m:volta[n])if(m>0){erro+=Math.abs(m-1);q++;}
        for(int d=0;d<8;d++){
            float soma=0; int k=0;
            for(int i=-2;i<=2;i++){float m=volta[n][Math.floorMod(d*LADOS/8+i,LADOS)]; if(m>0){soma+=m;k++;}}
            if(k>0&&soma/k<menor){menor=soma/k;lado=d;}
        }
        return (n==0?Fala.t("Esquerdo","Left"):Fala.t("Direito","Right"))+Fala.t(": erro médio ",": average error ")+Math.round(erro*100/q)+Fala.t("% (até 10% é normal), menor alcance em ","% (up to 10% is normal), shortest reach: ")+nomes[lado]+" ("+Math.round(menor*100)+"%)";
    }
    /** Erro medio do giro em %, ou -1 enquanto a volta nao fecha. */
    int erro(int n){
        if(!completo(n))return -1;
        float soma=0; int k=0; for(float m:volta[n])if(m>0){soma+=Math.abs(m-1);k++;}
        return Math.round(soma*100/k);
    }
    private void testado(Canvas c,float a,float b,int k){
        if(!testados.contains(k)||forca(k)>0)return;
        t.setStyle(Paint.Style.FILL); t.setColor(Color.WHITE); c.drawCircle(cx+a*u,cy+b*u,.72f*u,t); t.setColor(0xff1f8bff); c.drawCircle(cx+a*u,cy+b*u,.5f*u,t);
    }
    private float medida(){return Math.min(getWidth()/129f,getHeight()/64f);}
    @Override protected void onDraw(Canvas c){
        boolean mexe=passo(); u=medida(); cx=getWidth()/2f; cy=getHeight()/2f-1.5f*u;
        if(brilho==null||medidaBrilho!=u){medidaBrilho=u; brilho=new RadialGradient(0,0,40*u,0x882f8bff,0x002f8bff,Shader.TileMode.CLAMP);}
        // luz azul refletida embaixo da tela
        c.save(); c.translate(cx,cy+20*u); c.scale(1,.24f); t.setStyle(Paint.Style.FILL); t.setColor(Color.WHITE); t.setShader(brilho); c.drawCircle(0,0,40*u,t); t.setShader(null); c.restore();
        q.set(cx-64.5f*u,cy-30.5f*u,cx+64.5f*u,cy+33.5f*u); t.setStyle(Paint.Style.FILL); t.setColor(Color.WHITE); c.drawBitmap(base,null,q,t);
        float luz=Math.min(1,Math.max((float)Math.hypot(eixo[0],eixo[1]),(float)Math.hypot(eixo[2],eixo[3]))); for(float f:forcas.values())luz=Math.max(luz,f);
        if(luz>.04f)for(int s=-1;s<=1;s+=2)for(int n=4;n>0;n--){ // a luz do controle responde junto
            float X=cx+s*40.3f*u; q.set(X-n*.55f*u,cy-(13.5f+n*.3f)*u,X+n*.55f*u,cy-(.5f-n*.3f)*u); t.setColor(cor(n==1?0xffffff:0x4da3ff,(n==1?.9f:.28f)*luz)); c.drawRoundRect(q,n*.55f*u,n*.55f*u,t);
        }
        gatilho(c,-1,true,android.view.KeyEvent.KEYCODE_BUTTON_L2,"L2",l2); gatilho(c,1,true,android.view.KeyEvent.KEYCODE_BUTTON_R2,"R2",r2); gatilho(c,-1,false,android.view.KeyEvent.KEYCODE_BUTTON_L1,"L1",0); gatilho(c,1,false,android.view.KeyEvent.KEYCODE_BUTTON_R1,"R1",0);
        vidro(c);
        seta(c,0,android.view.KeyEvent.KEYCODE_DPAD_UP); seta(c,90,android.view.KeyEvent.KEYCODE_DPAD_RIGHT); seta(c,180,android.view.KeyEvent.KEYCODE_DPAD_DOWN); seta(c,270,android.view.KeyEvent.KEYCODE_DPAD_LEFT);
        acao(c,51,-3.4f,android.view.KeyEvent.KEYCODE_BUTTON_A,0,0xff3f86ff); acao(c,55.6f,-8,android.view.KeyEvent.KEYCODE_BUTTON_B,1,0xffff5468); acao(c,46.4f,-8,android.view.KeyEvent.KEYCODE_BUTTON_X,2,0xffe070c8); acao(c,51,-12.6f,android.view.KeyEvent.KEYCODE_BUTTON_Y,3,0xff22b98a);
        pilula(c,-43.9f,android.view.KeyEvent.KEYCODE_BUTTON_SELECT); pilula(c,43.9f,android.view.KeyEvent.KEYCODE_BUTTON_START);
        analogico(c,-1,eixo[0],eixo[1],android.view.KeyEvent.KEYCODE_BUTTON_THUMBL); analogico(c,1,eixo[2],eixo[3],android.view.KeyEvent.KEYCODE_BUTTON_THUMBR);
        testado(c,-51,-14.9f,android.view.KeyEvent.KEYCODE_DPAD_UP); testado(c,-51,-1.1f,android.view.KeyEvent.KEYCODE_DPAD_DOWN); testado(c,-57.9f,-8,android.view.KeyEvent.KEYCODE_DPAD_LEFT); testado(c,-44.1f,-8,android.view.KeyEvent.KEYCODE_DPAD_RIGHT);
        testado(c,52.7f,-1.7f,android.view.KeyEvent.KEYCODE_BUTTON_A); testado(c,57.3f,-6.3f,android.view.KeyEvent.KEYCODE_BUTTON_B); testado(c,48.1f,-6.3f,android.view.KeyEvent.KEYCODE_BUTTON_X); testado(c,52.7f,-10.9f,android.view.KeyEvent.KEYCODE_BUTTON_Y);
        testado(c,-45.7f,-16.6f,android.view.KeyEvent.KEYCODE_BUTTON_SELECT); testado(c,45.7f,-16.6f,android.view.KeyEvent.KEYCODE_BUTTON_START); testado(c,-51.5f,5.6f,android.view.KeyEvent.KEYCODE_BUTTON_THUMBL); testado(c,51.5f,5.6f,android.view.KeyEvent.KEYCODE_BUTTON_THUMBR);
        testado(c,-53.4f,-21.9f,android.view.KeyEvent.KEYCODE_BUTTON_L1); testado(c,53.4f,-21.9f,android.view.KeyEvent.KEYCODE_BUTTON_R1); testado(c,-52.6f,-26.4f,android.view.KeyEvent.KEYCODE_BUTTON_L2); testado(c,52.6f,-26.4f,android.view.KeyEvent.KEYCODE_BUTTON_R2);
        if(mexe)postInvalidateOnAnimation();
    }
    /** Onde cabe texto por cima do vidro desenhado, em pixels: esquerda, topo, direita, base. */
    int[] vidro(){float k=medida(),X=getWidth()/2f,Y=getHeight()/2f-1.5f*k;
        return new int[]{(int)(X-35*k),(int)(Y-19.5f*k),(int)(X+35*k),(int)(Y+16.5f*k)};}
}
