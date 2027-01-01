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
            else mostrar("Sem permissão","Sem ela o app não fala com o controle. Nada mudou.","Tentar de novo");
        }
    };

    @Override public void onCreate(Bundle b){
        super.onCreate(b); v=new Visual(this); LinearLayout p=v.pagina();
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); p.addView(topo);
        v.icone(topo,R.drawable.i_controle,Visual.CLARO,30);
        v.texto(topo,"Calibrar analógicos",26,Visual.CLARO,false).setPadding(v.dp(12),0,0,0);
        console=new Console(this); p.addView(console,new LinearLayout.LayoutParams(-1,0,1));
        titulo=meio(p,26,Visual.CLARO); passo=meio(p,16,Visual.CINZA);
        LinearLayout fila=v.caixa(false); fila.setGravity(Gravity.CENTER); p.addView(fila);
        acao=v.botao(fila,Visual.CLARO,Visual.FUNDO,50); acao.getLayoutParams().width=v.dp(260); acao.setFilterTouchesWhenObscured(true);
        acao.setOnClickListener(x -> tocou());
        Button voltar=v.botao(fila,0x1affffff,Visual.CLARO,50); voltar.getLayoutParams().width=v.dp(200); voltar.setText("Sair");
        voltar.setOnClickListener(x -> finish());
        registerReceiver(resposta,new IntentFilter(PEDIDO),Context.RECEIVER_NOT_EXPORTED); pediu=true;
        mostrar("Para quem trocou o analógico","É provisório: reiniciar o Portal desfaz. Durante a calibração os botões param; use o toque.","Começar");
    }
    private TextView meio(LinearLayout p,int letra,int cor){
        TextView t=v.texto(p,"",letra,cor,false); t.getLayoutParams().width=-1; t.setGravity(Gravity.CENTER); t.setPadding(0,v.dp(2),0,v.dp(4)); return t;
    }
    private void mostrar(String a,String b,String botao){
        tela.post(() -> {if(isDestroyed())return; titulo.setText(a); passo.setText(b); acao.setText(botao==null?"Aguarde":botao); acao.setEnabled(botao!=null); acao.setAlpha(botao==null?.4f:1);});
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
        if(d==null){mostrar("Não achei o controle","Deixe o USB Hub em DualSense no painel rápido e tente de novo.","Tentar de novo");return;}
        UsbManager m=getSystemService(UsbManager.class);
        if(m.hasPermission(d)){iniciar(d);return;}
        m.requestPermission(d,PendingIntent.getBroadcast(this,0,new Intent(PEDIDO).setPackage(getPackageName()),PendingIntent.FLAG_MUTABLE));
    }
    private void iniciar(UsbDevice d){
        if(ocupado||sair)return;
        ocupado=true; fim=false; mostrar("Conectando","Não encoste nos analógicos.",null);
        fundo.execute(() -> {
            String erro=null;
            try{calibrar(d);}catch(IOException|RuntimeException e){erro=e.getMessage()==null?e.getClass().getSimpleName():e.getMessage();}
            String motivo=erro;
            tela.post(() -> {
                ocupado=false; if(isDestroyed())return;
                pronto=motivo==null;
                if(pronto)mostrar("Calibrado","Confira girando no teste. Se ficou pior, reinicie o Portal e volta ao que era.","Ver o resultado");
                else mostrar("Parei",motivo+" Se algo ficou estranho, reinicie o Portal.","Tentar de novo");
            });
        });
    }

    private void calibrar(UsbDevice d) throws IOException {
        UsbInterface hid=null;
        for(int i=0;i<d.getInterfaceCount();i++)if(d.getInterface(i).getInterfaceClass()==UsbConstants.USB_CLASS_HID)hid=d.getInterface(i);
        UsbDeviceConnection c=hid==null?null:getSystemService(UsbManager.class).openDevice(d);
        if(c==null)throw new IOException("O Android não abriu o controle.");
        Hid h=new Hid(c,hid); boolean alcance=false;
        try{
            if(!c.claimInterface(hid,true))throw new IOException("O Android não liberou o controle.");
            h.medir();
            h.enviar(0x80,3,3);
            if(h.resposta(0x81,1)!=TRANCADA)throw new IOException("A memória do controle não está protegida. Não comecei.");
            for(int s=3;s>0&&!sair;s--){mostrar("Solte os dois analógicos","Não encoste neles. Medindo o centro em "+s,null); SystemClock.sleep(1000);}
            if(sair)return;
            mostrar("Medindo o centro","Não encoste nos analógicos.",null);
            h.comando(1,1,0x83010101);
            try{for(int i=0;i<5;i++){SystemClock.sleep(150); h.comando(3,1,0x83010101);}}
            finally{SystemClock.sleep(300); h.comando(2,1,0x83010102);}
            if(sair)return;
            alcance=true; h.comando(1,2,0x83010201);
            girar(c,hid);
        }finally{
            if(alcance&&!fim){ // saiu ou falhou no meio: o controle aceita o que leu ate aqui
                Context app=getApplicationContext();
                tela.post(() -> Toast.makeText(app,"Calibração incompleta. Reinicie o Portal para desfazer.",Toast.LENGTH_LONG).show());
            }
            try{if(alcance)h.comando(2,2,0x83010202);}
            finally{c.releaseInterface(hid); c.close();} // solta o controle de volta para o Android
        }
    }
    /** Le as posicoes ate cada analogico dar as voltas e o dono tocar em Terminei. */
    private void girar(UsbDeviceConnection c,UsbInterface hid) throws IOException {
        UsbEndpoint entrada=null;
        for(int i=0;i<hid.getEndpointCount();i++)if(hid.getEndpoint(i).getDirection()==UsbConstants.USB_DIR_IN)entrada=hid.getEndpoint(i);
        if(entrada==null)throw new IOException("O controle não mostra a posição.");
        byte[] r=new byte[64]; boolean[][] lados=new boolean[2][48]; int[] n={0,0}; boolean liberado=false;
        long comeco=SystemClock.elapsedRealtime(), lido=comeco; placar(n,false);
        while(!fim&&!sair){
            int q=c.bulkTransfer(entrada,r,r.length,200); long agora=SystemClock.elapsedRealtime();
            if(q<5||r[0]!=1){if(agora-lido>4000)throw new IOException("O controle parou de responder."); continue;}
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
        mostrar("Gire os dois, encostando na borda",
            "Devagar, para os dois lados.  Esquerdo "+Math.min(n[0],VOLTAS)+" de "+VOLTAS+"   Direito "+Math.min(n[1],VOLTAS)+" de "+VOLTAS,pode?"Terminei":null);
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
            for(int r:new int[]{0x80,0x81,0x82,0x83})if(tamanho[r]<4||tamanho[r]>255)throw new IOException("Este controle não aceita a calibração.");
        }
        void enviar(int id,int... dados) throws IOException {
            byte[] b=new byte[tamanho[id]+1]; b[0]=(byte)id; for(int i=0;i<dados.length;i++)b[i+1]=(byte)dados[i];
            if(c.controlTransfer(0x21,9,0x300|id,porta,b,b.length,1000)!=b.length)throw new IOException("O controle recusou o comando.");
        }
        int resposta(int id,int de) throws IOException {
            byte[] b=new byte[tamanho[id]+1]; int n=c.controlTransfer(0xa1,1,0x300|id,porta,b,b.length,1000);
            if(n<de+4)throw new IOException("O controle não respondeu.");
            return java.nio.ByteBuffer.wrap(b).getInt(de);
        }
        void comando(int fase,int tipo,int esperado) throws IOException {
            enviar(0x82,fase,1,tipo); int r=resposta(0x83,0);
            if(r!=esperado)throw new IOException("Resposta inesperada do controle ("+Integer.toHexString(r)+").");
        }
    }
}
