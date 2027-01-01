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
    private final String GIRE = Fala.t("Gire cada analógico encostando na borda até fechar a volta. Toque no desenho para recomeçar.","Rotate each stick along the edge until the circle closes. Tap the drawing to start over.");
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
        v.voltar(topo);
        v.icone(topo, R.drawable.i_controle, Visual.CLARO, 30);
        TextView titulo = v.texto(topo, Fala.t("Controle","Controls"), 26, Visual.CLARO, false);
        titulo.setPadding(dp(12), 0, 0, 0);
        dica = v.texto(topo, "", 15, Visual.CINZA, false);
        dica.setGravity(Gravity.END);
        topo.addView(new Space(this), 3, new LinearLayout.LayoutParams(0, 1, 1));

        v.pequeno(topo, R.drawable.i_vibrar, Fala.t("Vibração e gatilhos","Rumble and triggers"), x -> startActivity(new android.content.Intent(this, Testar.class)));
        v.pequeno(topo, R.drawable.i_alvo, Fala.t("Calibrar","Calibrate"), x -> startActivity(new android.content.Intent(this, Calibrar.class)));

        // O texto fica no vidro do Portal desenhado.
        FrameLayout palco = new FrameLayout(this);
        LinearLayout.LayoutParams vao = new LinearLayout.LayoutParams(-1, 0, 1);
        vao.topMargin = dp(18); // colado nos botoes de cima, o R2 parecia menor que o L2
        corpo.addView(palco, vao);
        console = new Console(this);
        palco.addView(console, new FrameLayout.LayoutParams(-1, -1));
        palco.setMinimumHeight(dp(300));
        LinearLayout vidro = v.caixa(true);
        vidro.setGravity(Gravity.CENTER);
        palco.addView(vidro, new FrameLayout.LayoutParams(-2, -2));
        resultado = centro(vidro, Fala.t("Aperte um botão","Press a button"), 30, Visual.CLARO);
        anterior = centro(vidro, Fala.t("Ele aparece apertado no desenho","It lights up on the drawing"), 15, Visual.CINZA);
        leitura = centro(vidro, Fala.t("Mova um analógico para começar","Move a stick to begin"), 15, Visual.AZUL);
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
        console.setOnClickListener(x -> { console.recomecar(); giro.setText(convite()); });
        LinearLayout linha = v.caixa(false);
        linha.setGravity(Gravity.CENTER_VERTICAL);
        linha.setBackground(v.cartao());
        linha.setPadding(dp(18), dp(4), dp(6), dp(4));
        v.icone(linha, R.drawable.i_teclado, 0xff8fc7ff, 24);
        EditText campo = new EditText(this);
        campo.setSingleLine(true);
        campo.setHint(Fala.t("Toque aqui e escreva para testar o teclado","Tap here and type to test the keyboard"));
        campo.setHintTextColor(0xff7f8a9c);
        campo.setTextColor(Visual.CLARO);
        campo.setTextSize(16);
        campo.setBackground(null);
        campo.setPadding(dp(14), dp(10), dp(14), dp(10));
        campo.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_DONE | android.view.inputmethod.EditorInfo.IME_FLAG_NO_EXTRACT_UI);
        campo.setShowSoftInputOnFocus(false);
        campo.setSaveEnabled(false);
        campo.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        // A tela abre com o campo em foco para o PC escrever; o teclado so aparece quando o dono toca.
        campo.setOnClickListener(x -> getSystemService(android.view.inputmethod.InputMethodManager.class).showSoftInput(campo, 0));
        linha.addView(campo, new LinearLayout.LayoutParams(0, -2, 1));
        TextView conta = v.texto(linha, "", 15, Visual.CINZA, false);
        conta.setPadding(0, 0, dp(12), 0);
        View limpar = v.redondo(linha, R.drawable.i_limpar, Fala.t("Limpar","Clear"), x -> campo.setText(""));
        limpar.setVisibility(View.INVISIBLE);
        campo.addTextChangedListener(new android.text.TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void afterTextChanged(android.text.Editable s) {
                int n = Character.codePointCount(s, 0, s.length()); // emoji conta como um
                conta.setText(n == 0 ? "" : Fala.t("Caracteres: ","Characters: ") + n);
                limpar.setVisibility(n == 0 ? View.INVISIBLE : View.VISIBLE);
            }
        });
        corpo.addView(linha, new LinearLayout.LayoutParams(-1, -2));
        campo.requestFocus();
        giro.setText(convite());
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
            if (!(s + d).isEmpty()) giro.setText(s + (s.isEmpty() || d.isEmpty() ? "" : "     ") + d + antes());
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
                leitura.setText(ultimo+Fala.t("\nCentro  ·  ","\nCenter  ·  ")+(agora-desde)+" ms");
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
        folga.setText(solto?Fala.t("Solto: esquerdo ","Released: left ")+Math.round(e*100)+Fala.t("%, direito ","%, right ")+Math.round(d*100)+"%":"");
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
        giro.setText(convite());
    }
    private static android.content.SharedPreferences notas(android.content.Context c) { return c.getSharedPreferences("giro", 0); }
    private static int ligada(android.content.Context c) {
        return android.provider.Settings.Global.getInt(c.getContentResolver(), android.provider.Settings.Global.BOOT_COUNT, 0);
    }
    /** O ultimo giro medido vira o "antes", e fica anotado em qual ligada do Portal a calibracao foi feita. */
    static void calibrou(android.content.Context c) {
        android.content.SharedPreferences n = notas(c);
        int agora = ligada(c);
        android.content.SharedPreferences.Editor e = n.edit();
        // Calibrar duas vezes na mesma ligada mantem o "antes" original; giro de outra ligada nao serve.
        if (n.getInt("ligada", -1) != agora || n.getInt("antes0", -1) < 0) {
            boolean vale = n.getInt("giroLigada", -1) == agora && n.getInt("ligada", -1) != agora;
            e.putInt("antes0", vale ? n.getInt("giro0", -1) : -1).putInt("antes1", vale ? n.getInt("giro1", -1) : -1);
        }
        e.putInt("ligada", agora).remove("giro0").remove("giro1").apply();
    }
    private String antes() {
        if (notas(this).getInt("ligada", -1) != ligada(this)) return passado();
        int e = notas(this).getInt("antes0", -1), d = notas(this).getInt("antes1", -1);
        return e < 0 || d < 0 ? passado() : Fala.t("\nAntes de calibrar: esquerdo ","\nBefore calibration: left ") + e + Fala.t("%, direito ","%, right ") + d + "%";
    }
    /** O giro mais antigo guardado, para ver se o analogico piorou com o tempo. So aparece depois de uma semana. */
    private String passado() {
        String[] q = notas(this).getString("historico", "").split(";")[0].split(",");
        if (q.length != 3) return "";
        try {
            java.time.LocalDate dia = java.time.LocalDate.ofEpochDay(Long.parseLong(q[0]));
            if (dia.isAfter(java.time.LocalDate.now().minusDays(7))) return "";
            return Fala.t("\nTeste de ","\nTest from ") + dia.format(java.time.format.DateTimeFormatter.ofLocalizedDate(java.time.format.FormatStyle.SHORT))
                + Fala.t(": esquerdo ",": left ") + q[1] + Fala.t("%, direito ","%, right ") + q[2] + "%";
        } catch (NumberFormatException | java.time.DateTimeException e) { return ""; }
    }
    /** Um giro por dia, ate 60; o primeiro nunca sai, porque e a comparacao. */
    private static String guardar(String historico, long dia, int e, int d) {
        List<String> l = new ArrayList<>();
        for (String s : historico.split(";")) if (!s.isEmpty() && !s.startsWith(dia + ",")) l.add(s);
        l.add(dia + "," + e + "," + d);
        if (l.size() > 60) l.remove(1);
        return String.join(";", l);
    }
    private String convite() {
        int quando = notas(this).getInt("ligada", -1);
        return quando < 0 || quando == ligada(this) ? GIRE : Fala.t("O Portal reiniciou depois da calibração. Gire os dois para conferir se precisa calibrar de novo.","The Portal restarted after calibration. Rotate both sticks to check if you need to calibrate again.");
    }
    @Override protected void onPause() {
        if (console.erro(0) >= 0 && console.erro(1) >= 0) {
            android.content.SharedPreferences.Editor n = notas(this).edit()
                .putInt("giro0", console.erro(0)).putInt("giro1", console.erro(1)).putInt("giroLigada", ligada(this))
                .putString("historico", guardar(notas(this).getString("historico", ""), java.time.LocalDate.now().toEpochDay(), console.erro(0), console.erro(1)));
            // Ja conferiu depois de reiniciar: o aviso cumpriu o papel.
            if (notas(this).getInt("ligada", -1) != ligada(this)) n.remove("ligada").remove("antes0").remove("antes1");
            n.apply();
        }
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
    /** O nome que esta impresso no Portal, e nao o do Android. */
    private static String nome(int codigo) {
        switch (codigo) {
            case KeyEvent.KEYCODE_BUTTON_A: return "✕";
            case KeyEvent.KEYCODE_BUTTON_B: return "○";
            case KeyEvent.KEYCODE_BUTTON_X: return "□";
            case KeyEvent.KEYCODE_BUTTON_Y: return "△";
            case KeyEvent.KEYCODE_DPAD_UP: return "↑";
            case KeyEvent.KEYCODE_DPAD_DOWN: return "↓";
            case KeyEvent.KEYCODE_DPAD_LEFT: return "←";
            case KeyEvent.KEYCODE_DPAD_RIGHT: return "→";
            case KeyEvent.KEYCODE_BUTTON_THUMBL: return "L3";
            case KeyEvent.KEYCODE_BUTTON_THUMBR: return "R3";
            case KeyEvent.KEYCODE_BUTTON_SELECT: return "Create";
            case KeyEvent.KEYCODE_BUTTON_START: return "Options";
            case KeyEvent.KEYCODE_BUTTON_MODE: return "PS";
            default: return KeyEvent.keyCodeToString(codigo).replace("KEYCODE_","").replace("BUTTON_","");
        }
    }
    private void apertar(int codigo) {
        if (pressionados.contains(codigo)) return;
        if (pressionados.isEmpty()) {
            inicio = SystemClock.uptimeMillis();
            if (total>0) anterior.setText(Fala.t("Anterior   ","Previous   ")+resultado.getText());
        }
        pressionados.add(codigo);
        String nome = nome(codigo);
        grupo = pressionados.size() == 1 ? nome : grupo + " + " + nome;
        resultado.setText(grupo);
        console.apertar(codigo);
        contar();
    }
    private void contar() {
        int n = console.testados.size(), de = Console.BOTOES.length;
        if (n > 0) dica.setText(n < de ? n + Fala.t(" de "," of ") + de + Fala.t(" botões responderam"," buttons responded") : Fala.t("Os ","All ") + de + Fala.t(" botões responderam"," buttons responded"));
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
        // O nome e o numero que o Android deu: mostra ate botao que nao esta no desenho, como o PS.
        if (dica != null && e.getAction() == KeyEvent.ACTION_DOWN) dica.setText("Android: " + nome + " (" + codigo + ")");
        if (resultado == null || !(nome.startsWith("BUTTON_") || nome.startsWith("DPAD_")))
            return super.dispatchKeyEvent(e);
        if (e.getAction() == KeyEvent.ACTION_DOWN) apertar(codigo);
        else if (e.getAction() == KeyEvent.ACTION_UP) soltar(codigo);
        return true;
    }
}
