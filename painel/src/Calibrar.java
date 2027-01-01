package org.portalmcp.painel;

import android.app.*;
import android.content.*;
import android.graphics.Color;
import android.hardware.usb.*;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.io.IOException;
import java.util.concurrent.*;

/**
 * Calibra o centro e o alcance dos analogicos do DualSense interno. Comandos do projeto dualshock-tools (MIT, the_al).
 * So a calibracao provisoria: gravar na memoria do controle fica fora de proposito, e sem a trava dela ligada nada comeca.
 */
public final class Calibrar extends Activity {
    private static final String PEDIDO="org.portalmcp.painel.USB";
    private static final int SONY=0x054c, DUALSENSE=0x0ce6, TRANCADA=0x03030201, VOLTAS=4;
    private final ExecutorService fundo=Executors.newSingleThreadExecutor();
    private final Handler tela=new Handler(Looper.getMainLooper());
    private Visual v; private Console console; private TextView titulo, passo; private Button acao;
    private volatile boolean fim, sair; private volatile int[] voltas={0,0};
    private boolean ocupado, pronto, pediu;
    private final BroadcastReceiver resposta=new BroadcastReceiver(){
        @Override public void onReceive(Context c,Intent i){
            UsbDevice d=achar();
            if(d!=null&&getSystemService(UsbManager.class).hasPermission(d))iniciar(d);
            else mostrar(Fala.t("Sem permissão","No permission"),Fala.t("Sem ela o app não fala com o controle. Nada mudou.","Without it the app cannot talk to the controller. Nothing changed."),Fala.t("Tentar de novo","Try again"));
        }
    };

    @Override public void onCreate(Bundle b){
        super.onCreate(b); v=new Visual(this); LinearLayout p=v.pagina();
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); p.addView(topo);
        v.icone(topo,R.drawable.i_controle,Visual.CLARO,30);
        v.texto(topo,Fala.t("Calibrar analógicos","Calibrate sticks"),26,Visual.CLARO,false).setPadding(v.dp(12),0,0,0);
        console=new Console(this); p.addView(console,new LinearLayout.LayoutParams(-1,0,1));
        titulo=meio(p,26,Visual.CLARO); passo=meio(p,16,Visual.CINZA);
        LinearLayout fila=v.caixa(false); fila.setGravity(Gravity.CENTER); fila.setPadding(0,v.dp(10),0,0); p.addView(fila);
        acao=v.botao(fila,Visual.CLARO,Visual.FUNDO,50); acao.getLayoutParams().width=v.dp(260); acao.setFilterTouchesWhenObscured(true);
        acao.setOnClickListener(x -> tocou());
        Button voltar=v.botao(fila,0x1affffff,Visual.CLARO,50); voltar.getLayoutParams().width=v.dp(200); v.rotulo(voltar,R.drawable.i_sair,Fala.t("Sair","Exit"));
        voltar.setOnClickListener(x -> finish());
        registerReceiver(resposta,new IntentFilter(PEDIDO),Context.RECEIVER_NOT_EXPORTED); pediu=true;
        mostrar(Fala.t("Para quem trocou o analógico","For replaced sticks"),Fala.t("É provisório: reiniciar o Portal deve desfazer. Durante a calibração os botões param; use o toque.","It is temporary: restarting the Portal should undo it. Buttons stop working during calibration; use touch."),Fala.t("Começar","Start"));
    }
    private TextView meio(LinearLayout p,int letra,int cor){
        TextView t=v.texto(p,"",letra,cor,false); t.getLayoutParams().width=-1; t.setGravity(Gravity.CENTER); t.setPadding(0,v.dp(2),0,v.dp(4)); return t;
    }
    private void mostrar(String a,String b,String botao){
        tela.post(() -> {if(isDestroyed())return; titulo.setText(a); passo.setText(b); v.rotulo(acao,botao==null?R.drawable.i_lua:R.drawable.i_alvo,botao==null?Fala.t("Aguarde","Please wait"):botao); acao.setEnabled(botao!=null); acao.setAlpha(botao==null?.4f:1);});
    }
    private UsbDevice achar(){
        for(UsbDevice d:getSystemService(UsbManager.class).getDeviceList().values())
            if(d.getVendorId()==SONY&&d.getProductId()==DUALSENSE)return d;
        return null;
    }
    private void tocou(){
        if(pronto){finish();return;}
        if(ocupado){fim=true;return;}
        UsbDevice d=achar();
        if(d==null){mostrar(Fala.t("Não achei o controle","Controller not found"),Fala.t("Deixe o USB Hub em DualSense no painel rápido e tente de novo.","Set USB Hub to DualSense in quick settings and try again."),Fala.t("Tentar de novo","Try again"));return;}
        UsbManager m=getSystemService(UsbManager.class);
        if(m.hasPermission(d)){iniciar(d);return;}
        m.requestPermission(d,PendingIntent.getBroadcast(this,0,new Intent(PEDIDO).setPackage(getPackageName()),PendingIntent.FLAG_MUTABLE));
    }
    private void iniciar(UsbDevice d){
        if(ocupado||sair)return;
        ocupado=true; fim=false; mostrar(Fala.t("Conectando","Connecting"),Fala.t("Não encoste nos analógicos.","Do not touch the sticks."),null);
        fundo.execute(() -> {
            String erro=null;
            try{calibrar(d);}catch(IOException|RuntimeException e){erro=e.getMessage()==null?e.getClass().getSimpleName():e.getMessage();}
            String motivo=erro;
            tela.post(() -> {
                ocupado=false; if(isDestroyed())return;
                pronto=motivo==null;
                if(pronto)Treino.calibrou(this);
                if(pronto)mostrar(Fala.t("Calibrado","Calibrated"),Fala.t("Confira girando no teste. Se ficou pior, reinicie o Portal e volta ao que era.","Check it by rotating the sticks in the test. If it got worse, restart the Portal to go back."),Fala.t("Ver o resultado","See the result"));
                else mostrar(Fala.t("Parei","Stopped"),motivo+Fala.t(" Se algo ficou estranho, reinicie o Portal."," If anything feels off, restart the Portal."),Fala.t("Tentar de novo","Try again"));
            });
        });
    }

    private void calibrar(UsbDevice d) throws IOException {
        UsbInterface hid=null;
        for(int i=0;i<d.getInterfaceCount();i++)if(d.getInterface(i).getInterfaceClass()==UsbConstants.USB_CLASS_HID)hid=d.getInterface(i);
        UsbDeviceConnection c=hid==null?null:getSystemService(UsbManager.class).openDevice(d);
        if(c==null)throw new IOException(Fala.t("O Android não abriu o controle.","Android could not open the controller."));
        Hid h=new Hid(c,hid); boolean alcance=false;
        try{
            if(!c.claimInterface(hid,true))throw new IOException(Fala.t("O Android não liberou o controle.","Android did not release the controller."));
            h.medir();
            h.enviar(0x80,3,3);
            if(h.resposta(0x81,1)!=TRANCADA)throw new IOException(Fala.t("A memória do controle não está protegida. Não comecei.","The controller memory is not write-protected. Nothing was started."));
            for(int s=3;s>0&&!sair;s--){mostrar(Fala.t("Solte os dois analógicos","Let go of both sticks"),Fala.t("Não encoste neles. Medindo o centro em ","Do not touch them. Measuring the center in ")+s,null); SystemClock.sleep(1000);}
            if(sair)return;
            mostrar(Fala.t("Medindo o centro","Measuring the center"),Fala.t("Não encoste nos analógicos.","Do not touch the sticks."),null);
            h.comando(1,1,0x83010101);
            try{for(int i=0;i<5;i++){SystemClock.sleep(150); h.comando(3,1,0x83010101);}}
            finally{SystemClock.sleep(300); h.comando(2,1,0x83010102);}
            if(sair)return;
            alcance=true; h.comando(1,2,0x83010201);
            girar(c,hid);
        }finally{
            if(alcance&&!fim){ // saiu ou falhou no meio: o controle aceita o que leu ate aqui
                Context app=getApplicationContext();
                tela.post(() -> Toast.makeText(app,Fala.t("Calibração incompleta. Reinicie o Portal para desfazer.","Calibration incomplete. Restart the Portal to undo it."),Toast.LENGTH_LONG).show());
            }
            try{if(alcance)h.comando(2,2,0x83010202);}
            finally{c.releaseInterface(hid); c.close();} // solta o controle de volta para o Android
        }
    }
    /** Le as posicoes ate cada analogico dar as voltas e o dono tocar em Terminei. */
    private void girar(UsbDeviceConnection c,UsbInterface hid) throws IOException {
        UsbEndpoint entrada=null;
        for(int i=0;i<hid.getEndpointCount();i++)if(hid.getEndpoint(i).getDirection()==UsbConstants.USB_DIR_IN)entrada=hid.getEndpoint(i);
        if(entrada==null)throw new IOException(Fala.t("O controle não mostra a posição.","The controller does not report its position."));
        byte[] r=new byte[64]; boolean[][] lados=new boolean[2][48]; int[] n={0,0}; boolean liberado=false;
        long comeco=SystemClock.elapsedRealtime(), lido=comeco; placar(n,false);
        while(!fim&&!sair){
            int q=c.bulkTransfer(entrada,r,r.length,200); long agora=SystemClock.elapsedRealtime();
            if(q<5||r[0]!=1){if(agora-lido>4000)throw new IOException(Fala.t("O controle parou de responder.","The controller stopped answering.")); continue;}
            lido=agora; float[] e=new float[4]; boolean mudou=false;
            for(int i=0;i<4;i++)e[i]=((r[i+1]&255)-127.5f)/127.5f;
            for(int a=0;a<2;a++){
                if(Math.hypot(e[a*2],e[a*2+1])<.6)continue;
                lados[a][Math.floorMod((int)Math.round(Math.atan2(e[a*2+1],e[a*2])*48/(Math.PI*2)),48)]=true;
                int f=0; for(boolean b:lados[a])if(b)f++;
                if(f>=46){n[a]++; java.util.Arrays.fill(lados[a],false); mudou=true;}
            }
            tela.post(() -> console.cru(e[0],e[1],e[2],e[3]));
            boolean pode=n[0]>=VOLTAS&&n[1]>=VOLTAS&&agora-comeco>15_000;
            if(mudou||pode!=liberado){liberado=pode; placar(n,pode);}
        }
    }
    private void placar(int[] n,boolean pode){
        mostrar(Fala.t("Gire os dois, encostando na borda","Rotate both sticks along the edge"),
            Fala.t("Devagar, para os dois lados.  Esquerdo ","Slowly, both directions.  Left ")+Math.min(n[0],VOLTAS)+Fala.t(" de "," of ")+VOLTAS+Fala.t("   Direito ","   Right ")+Math.min(n[1],VOLTAS)+Fala.t(" de "," of ")+VOLTAS,pode?Fala.t("Terminei","Done"):null);
    }
    @Override protected void onStop(){sair=true; super.onStop(); if(!isFinishing())finish();}
    @Override protected void onDestroy(){if(pediu)unregisterReceiver(resposta); fundo.shutdown(); super.onDestroy();}

    /** Relatorios de recurso do HID. O tamanho de cada um vem do proprio controle. */
    private static final class Hid {
        private final UsbDeviceConnection c; private final int porta; private final int[] tamanho=new int[256];
        Hid(UsbDeviceConnection c,UsbInterface i){this.c=c; porta=i.getId();}
        void medir() throws IOException {
            byte[] d=new byte[1024]; int n=c.controlTransfer(0x81,6,0x2200,porta,d,d.length,1000), id=0,bits=0,vezes=0;
            for(int i=0;i<n;){
                int b=d[i]&255, t=b&3; if(t==3)t=4; if(b==0xfe||i+t>=n)break;
                int valor=0; for(int k=0;k<t;k++)valor|=(d[i+1+k]&255)<<(8*k);
                switch(b&0xfc){case 0x84: id=valor&255; break; case 0x74: bits=valor; break; case 0x94: vezes=valor; break; case 0xb0: tamanho[id]+=bits*vezes/8; break; default:}
                i+=t+1;
            }
            for(int r:new int[]{0x80,0x81,0x82,0x83})if(tamanho[r]<4||tamanho[r]>255)throw new IOException(Fala.t("Este controle não aceita a calibração.","This controller does not accept calibration."));
        }
        void enviar(int id,int... dados) throws IOException {
            byte[] b=new byte[tamanho[id]+1]; b[0]=(byte)id; for(int i=0;i<dados.length;i++)b[i+1]=(byte)dados[i];
            if(c.controlTransfer(0x21,9,0x300|id,porta,b,b.length,1000)!=b.length)throw new IOException(Fala.t("O controle recusou o comando.","The controller rejected the command."));
        }
        int resposta(int id,int de) throws IOException {
            byte[] b=new byte[tamanho[id]+1]; int n=c.controlTransfer(0xa1,1,0x300|id,porta,b,b.length,1000);
            if(n<de+4)throw new IOException(Fala.t("O controle não respondeu.","The controller did not answer."));
            return java.nio.ByteBuffer.wrap(b).getInt(de);
        }
        void comando(int fase,int tipo,int esperado) throws IOException {
            enviar(0x82,fase,1,tipo); int r=resposta(0x83,0);
            if(r!=esperado)throw new IOException(Fala.t("Resposta inesperada do controle (","Unexpected controller answer (")+Integer.toHexString(r)+").");
        }
    }
}
