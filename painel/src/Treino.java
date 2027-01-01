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
    private TextView resultado, anterior, leitura, folga, dica, giro;
    private Console console;
    private final Eixos eixo = new Eixos();
    private final Runnable parado = this::verFolga;
    private static final String GIRE = "Gire cada analógico encostando na borda até fechar a volta. Toque no desenho para recomeçar.";
    private int total;
    private Visual v;
    private int dp(int n) { return v.dp(n); }

    @Override public void onCreate(Bundle b) {
        super.onCreate(b);
        v = new Visual(this);
        LinearLayout corpo = v.pagina();
        LinearLayout topo = v.caixa(false);
        topo.setGravity(Gravity.CENTER_VERTICAL);
        corpo.addView(topo);
        v.icone(topo, R.drawable.i_controle, Visual.CLARO, 30);
        TextView titulo = v.texto(topo, "Controle", 26, Visual.CLARO, false);
        titulo.setPadding(dp(12), 0, 0, 0);
        dica = v.texto(topo, "Para sair, use o voltar da tela", 15, Visual.CINZA, false);
        dica.setGravity(Gravity.END);
        topo.addView(new Space(this), 2, new LinearLayout.LayoutParams(0, 1, 1));

        Button calibrar = v.botao(topo, 0x1affffff, Visual.CLARO, 40);
        calibrar.setText("Calibrar");
        LinearLayout.LayoutParams lugar = (LinearLayout.LayoutParams) calibrar.getLayoutParams();
        lugar.width = -2;
        lugar.topMargin = 0; // com a margem padrao o botao sai cortado nesta fila baixa
        lugar.leftMargin = dp(16);
        calibrar.setPadding(dp(20), 0, dp(20), 0);
        calibrar.setOnClickListener(x -> startActivity(new android.content.Intent(this, Calibrar.class)));

        // O texto fica no vidro do Portal desenhado.
        FrameLayout palco = new FrameLayout(this);
        corpo.addView(palco, new LinearLayout.LayoutParams(-1, 0, 1));
        console = new Console(this);
        palco.addView(console, new FrameLayout.LayoutParams(-1, -1));
        palco.setMinimumHeight(dp(300));
        LinearLayout vidro = v.caixa(true);
        vidro.setGravity(Gravity.CENTER);
        palco.addView(vidro, new FrameLayout.LayoutParams(-2, -2));
        resultado = centro(vidro, "Aperte um botão", 30, Visual.CLARO);
        anterior = centro(vidro, "Ele aparece apertado no desenho", 15, Visual.CINZA);
        leitura = centro(vidro, "Mova um analógico para começar", 15, Visual.AZUL);
        folga = centro(vidro, "", 15, Visual.CINZA);
        console.addOnLayoutChangeListener((w, l, t, r, f, a1, a2, a3, a4) -> {
            int[] q = console.vidro();
            FrameLayout.LayoutParams ja = (FrameLayout.LayoutParams) vidro.getLayoutParams();
            // Sem isto cada medida pediria outra, sem fim.
            if (ja.width == q[2] - q[0] && ja.height == q[3] - q[1] && ja.leftMargin == q[0] && ja.topMargin == q[1]) return;
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(q[2] - q[0], q[3] - q[1]);
            int meio = (q[2] - q[0]) * 37 / 70; // entre os dois mostradores
            leitura.setMaxWidth(meio);
            folga.setMaxWidth(meio);
            lp.leftMargin = q[0];
            lp.topMargin = q[1];
            vidro.post(() -> vidro.setLayoutParams(lp));
        });
        giro = centro(corpo, GIRE, 15, Visual.CLARO);
        giro.getLayoutParams().width = -1;
        console.setOnClickListener(x -> { console.recomecar(); giro.setText(GIRE); });
        EditText campo = new EditText(this);
        campo.setSingleLine(true);
        campo.setHint("Teste de texto: digite ou cole uma frase");
        campo.setHintTextColor(0xff7f8a9c);
        campo.setTextColor(Visual.CLARO);
        campo.setTextSize(16);
        campo.setBackground(v.cartao());
        campo.setPadding(dp(18), dp(10), dp(18), dp(10));
        campo.setShowSoftInputOnFocus(false);
        campo.setSaveEnabled(false);
        campo.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        corpo.addView(campo, new LinearLayout.LayoutParams(-1, -2));
        campo.requestFocus();
    }
    private TextView centro(LinearLayout pai, String valor, int tamanho, int cor) {
        TextView t = v.texto(pai, valor, tamanho, cor, false);
        t.setGravity(Gravity.CENTER);
        t.setPadding(0, dp(3), 0, dp(3));
        return t;
    }

    private final class Eixos {
        float hatX, hatY;
        String ultimo = "";
        long desde;
        int dispositivo = -1;
        void mover(MotionEvent e) {
            if (dispositivo != e.getDeviceId()) {
                desde = 0;
                dispositivo = e.getDeviceId();
            }
            float x=e.getAxisValue(MotionEvent.AXIS_X), y=e.getAxisValue(MotionEvent.AXIS_Y);
            float z=e.getAxisValue(MotionEvent.AXIS_Z), rz=e.getAxisValue(MotionEvent.AXIS_RZ);
            console.ler(e);
            contar();
            String s = console.giro(0), d = console.giro(1);
            if (!(s + d).isEmpty()) giro.setText(s + (s.isEmpty() || d.isEmpty() ? "" : "     ") + d);
            float h=e.getAxisValue(MotionEvent.AXIS_HAT_X), v2=e.getAxisValue(MotionEvent.AXIS_HAT_Y);
            // So quando muda: o analogico nao pode soltar um direcional que veio como tecla.
            if (h!=hatX) direcional(hatX=h,KeyEvent.KEYCODE_DPAD_LEFT,KeyEvent.KEYCODE_DPAD_RIGHT);
            if (v2!=hatY) direcional(hatY=v2,KeyEvent.KEYCODE_DPAD_UP,KeyEvent.KEYCODE_DPAD_DOWN);
            long agora=e.getEventTime();
            if (Math.max(Math.max(Math.abs(x),Math.abs(y)),Math.max(Math.abs(z),Math.abs(rz))) > 0.015f) {
                if (desde==0) desde=agora;
                ultimo=String.format(Locale.ROOT,"X %+.2f   Y %+.2f\nZ %+.2f   RZ %+.2f",x,y,z,rz);
                leitura.setText(ultimo);
            } else if (desde!=0) {
                leitura.setText(ultimo+"\nCentro  ·  "+(agora-desde)+" ms");
                desde=0;
            }
            console.removeCallbacks(parado);
            console.postDelayed(parado,1500);
            console.invalidate();
        }
    }
    // Parado por 1,5 s perto do centro: mostra quanto cada um ficou fora do zero.
    private void verFolga() {
        float e=(float)Math.hypot(console.x,console.y), d=(float)Math.hypot(console.z,console.rz);
        boolean solto=e<0.35f && d<0.35f;
        folga.setText(solto?"Solto: esquerdo "+Math.round(e*100)+"%, direito "+Math.round(d*100)+"%":"");
        folga.setTextColor(Math.max(e,d)>0.1f?Visual.AMBAR:Visual.CINZA);
    }
    @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {
        if (console!=null && e.isFromSource(InputDevice.SOURCE_JOYSTICK) && e.getActionMasked()==MotionEvent.ACTION_MOVE) {
            eixo.mover(e);
            return true;
        }
        return super.dispatchGenericMotionEvent(e);
    }
    @Override protected void onRestart() {
        super.onRestart();
        console.recomecar(); // voltou da calibracao: o giro antigo nao vale mais
        giro.setText(GIRE);
    }
    @Override protected void onPause() {
        pressionados.clear();
        eixo.desde=0;
        console.soltarTudo();
        console.removeCallbacks(parado);
        super.onPause();
    }
    // No Portal o direcional chega como eixo, nao como tecla.
    private void direcional(float valor,int menos,int mais) {
        if (valor < -0.5f) apertar(menos); else soltar(menos);
        if (valor > 0.5f) apertar(mais); else soltar(mais);
    }
    private void apertar(int codigo) {
        if (pressionados.contains(codigo)) return;
        if (pressionados.isEmpty()) {
            inicio = SystemClock.uptimeMillis();
            if (total>0) anterior.setText("Anterior   "+resultado.getText());
        }
        pressionados.add(codigo);
        String nome = KeyEvent.keyCodeToString(codigo).replace("KEYCODE_","").replace("BUTTON_","").replace("DPAD_","");
        grupo = pressionados.size() == 1 ? nome : grupo + " + " + nome;
        resultado.setText(grupo);
        console.apertar(codigo);
        contar();
    }
    private void contar() {
        int n = console.testados.size(), de = Console.BOTOES.length;
        if (n > 0) dica.setText(n < de ? n + " de " + de + " botões responderam" : "Os " + de + " botões responderam");
    }
    private void soltar(int codigo) {
        console.soltar(codigo);
        if (!pressionados.remove(codigo) || !pressionados.isEmpty()) return;
        total++;
        resultado.setText(grupo + " · " + (SystemClock.uptimeMillis() - inicio) + " ms");
    }
    @Override public boolean dispatchKeyEvent(KeyEvent e) {
        int codigo = e.getKeyCode();
        String nome = KeyEvent.keyCodeToString(codigo).replace("KEYCODE_", "");
        if (resultado == null || !(nome.startsWith("BUTTON_") || nome.startsWith("DPAD_")))
            return super.dispatchKeyEvent(e);
        if (e.getAction() == KeyEvent.ACTION_DOWN) apertar(codigo);
        else if (e.getAction() == KeyEvent.ACTION_UP) soltar(codigo);
        return true;
    }
}
