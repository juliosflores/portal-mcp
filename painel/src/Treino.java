package org.portalmcp.painel;

import android.app.Activity;
import android.graphics.*;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.util.*;

public final class Treino extends Activity {
    private final LinkedHashSet<Integer> pressionados = new LinkedHashSet<>();
    private long inicio;
    private String grupo;
    private TextView resultado, anterior, leitura;
    private Eixos eixo;
    private int total;
    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }

    private TextView linha(LinearLayout raiz, String valor, int tamanho, int cor) {
        TextView texto = new TextView(this);
        texto.setText(valor);
        texto.setTextSize(tamanho);
        texto.setTextColor(cor);
        texto.setPadding(0, dp(5), 0, dp(5));
        raiz.addView(texto);
        return texto;
    }
    private LinearLayout coluna(LinearLayout pai) {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setGravity(Gravity.CENTER_VERTICAL);
        layout.setPadding(dp(22), dp(16), dp(22), dp(16));
        android.graphics.drawable.GradientDrawable fundo = new android.graphics.drawable.GradientDrawable();
        fundo.setColor(Painel.CARTAO);
        fundo.setCornerRadius(dp(18));
        layout.setBackground(fundo);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0,-1,1);
        lp.setMargins(dp(6),dp(8),dp(6),dp(8));
        pai.addView(layout,lp);
        return layout;
    }
    @Override public void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(Painel.FUNDO);
        getWindow().setNavigationBarColor(Painel.FUNDO);
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(Painel.FUNDO);
        scroll.setFillViewport(true);
        LinearLayout corpo = new LinearLayout(this);
        corpo.setOrientation(LinearLayout.VERTICAL);
        corpo.setGravity(Gravity.CENTER_VERTICAL);
        corpo.setPadding(dp(30), dp(18), dp(30), dp(18));
        scroll.addView(corpo);
        setContentView(scroll);
        linha(corpo, "PORTAL MCP    /    TREINO    0.4.0", 14, Painel.VERDE);
        linha(corpo, "Teste de controle", 28, Painel.CLARO).setTypeface(Typeface.DEFAULT_BOLD);
        LinearLayout lado = new LinearLayout(this);
        corpo.addView(lado, new LinearLayout.LayoutParams(-1,-2));
        LinearLayout a=coluna(lado), d=coluna(lado);
        linha(a, "BOTÕES", 13, Painel.CINZA);
        resultado = linha(a, "Aguardando o controle", 20, Painel.VERDE);
        anterior = linha(a, "Nenhuma combinação anterior", 14, Painel.CINZA);
        linha(a, "TEXTO", 13, Painel.CINZA);
        EditText campo = new EditText(this);
        campo.setSingleLine(true);
        campo.setHint("Digite ou cole uma frase");
        campo.setTextSize(18);
        campo.setShowSoftInputOnFocus(false);
        campo.setSaveEnabled(false);
        campo.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        a.addView(campo, new LinearLayout.LayoutParams(-1, dp(58)));
        campo.requestFocus();
        linha(d, "ANALÓGICOS    /    ESQUERDO E DIREITO", 13, Painel.CINZA);
        eixo = new Eixos();
        d.addView(eixo, new LinearLayout.LayoutParams(-1,dp(135)));
        leitura = linha(d, "Mova um analógico para começar", 16, Painel.VERDE);
        linha(corpo, "Voltar encerra o treino. A duração é medida no app. O texto não é salvo.", 14, Painel.CINZA);
    }
    private final class Eixos extends View {
        final Paint tinta = new Paint(Paint.ANTI_ALIAS_FLAG);
        float x,y,z,rz;
        String ultimo = "";
        long desde;
        int dispositivo = -1;
        Eixos() { super(Treino.this); }
        void desenhar(Canvas c,float cx,float cy,float r,float u,float v) {
            tinta.setStyle(Paint.Style.STROKE);
            tinta.setStrokeWidth(dp(2));
            tinta.setColor(0xff41607f);
            c.drawCircle(cx,cy,r,tinta);
            c.drawLine(cx-r,cy,cx+r,cy,tinta);
            c.drawLine(cx,cy-r,cx,cy+r,tinta);
            tinta.setStyle(Paint.Style.FILL);
            tinta.setColor(Painel.VERDE);
            c.drawCircle(cx+r*u,cy+r*v,dp(8),tinta);
        }
        @Override protected void onDraw(Canvas c) {
            float r=Math.min(getHeight()/2f,getWidth()/4f)-dp(10);
            desenhar(c,getWidth()/4f,getHeight()/2f,r,x,y);
            desenhar(c,3*getWidth()/4f,getHeight()/2f,r,z,rz);
        }
        void mover(MotionEvent e) {
            if (dispositivo != e.getDeviceId()) {
                desde = 0;
                dispositivo = e.getDeviceId();
            }
            x=e.getAxisValue(MotionEvent.AXIS_X); y=e.getAxisValue(MotionEvent.AXIS_Y);
            z=e.getAxisValue(MotionEvent.AXIS_Z); rz=e.getAxisValue(MotionEvent.AXIS_RZ);
            long agora=e.getEventTime();
            if (Math.max(Math.max(Math.abs(x),Math.abs(y)),Math.max(Math.abs(z),Math.abs(rz))) > 0.015f) {
                if (desde==0) desde=agora;
                ultimo=String.format(Locale.ROOT,"X %+.2f   Y %+.2f   Z %+.2f   RZ %+.2f",x,y,z,rz);
                leitura.setText(ultimo);
            } else if (desde!=0) {
                leitura.setText(ultimo+"\nCentro  ·  "+(agora-desde)+" ms");
                desde=0;
            }
            invalidate();
        }
    }
    @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {
        if (eixo!=null && e.isFromSource(InputDevice.SOURCE_JOYSTICK) && e.getActionMasked()==MotionEvent.ACTION_MOVE) {
            eixo.mover(e);
            return true;
        }
        return super.dispatchGenericMotionEvent(e);
    }
    @Override protected void onPause() {
        pressionados.clear();
        eixo.desde=0;
        super.onPause();
    }
    @Override public boolean dispatchKeyEvent(KeyEvent e) {
        int codigo = e.getKeyCode();
        String nome = KeyEvent.keyCodeToString(codigo).replace("KEYCODE_", "");
        if (resultado == null || !(nome.startsWith("BUTTON_") || nome.startsWith("DPAD_")))
            return super.dispatchKeyEvent(e);
        if (e.getAction() == KeyEvent.ACTION_DOWN) {
            if (pressionados.isEmpty()) {
                inicio = SystemClock.uptimeMillis();
                if (total>0) anterior.setText("Anterior   "+resultado.getText());
            }
            if (pressionados.add(codigo)) {
                nome=nome.replace("BUTTON_","").replace("DPAD_","");
                grupo = pressionados.size() == 1 ? nome : grupo + " + " + nome;
                resultado.setText(grupo);
            }
        } else if (e.getAction() == KeyEvent.ACTION_UP && pressionados.remove(codigo) && pressionados.isEmpty()) {
            total++;
            resultado.setText(grupo + "  ·  " + (SystemClock.uptimeMillis() - inicio) + " ms");
        }
        return true;
    }
}
