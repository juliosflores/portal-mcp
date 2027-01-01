package org.portalmcp.teste;

import android.app.Activity;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Alvo de treino do portal-mcp: sem permissao, sem internet, sem gravar nada. */
public class Tela extends Activity implements SurfaceHolder.Callback, Runnable {
  // Tamanhos conhecidos, para conferir a medida de video do MCP.
  private static final int[][] TAMANHOS = {{854, 480}, {1280, 720}, {1920, 1080}};

  private SurfaceView video;
  private TextView aviso;
  private int toques;
  private int tamanho;
  private volatile boolean desenhando;

  @Override
  protected void onCreate(Bundle estado) {
    super.onCreate(estado);
    LinearLayout tela = new LinearLayout(this);
    tela.setOrientation(LinearLayout.VERTICAL);
    tela.setPadding(40, 60, 40, 40);

    aviso = new TextView(this);
    aviso.setTextSize(22);
    aviso.setText("Toques: 0");
    tela.addView(aviso);

    LinearLayout linha = new LinearLayout(this);
    Button contar = new Button(this);
    contar.setText("Contar toque");
    contar.setOnClickListener(v -> aviso.setText("Toques: " + (++toques)));
    linha.addView(contar);
    Button trocar = new Button(this);
    trocar.setText("Trocar video");
    trocar.setOnClickListener(v -> {
      tamanho = (tamanho + 1) % TAMANHOS.length;
      aplicarTamanho();
    });
    linha.addView(trocar);
    EditText texto = new EditText(this);
    texto.setHint("Escreva aqui");
    linha.addView(texto, new LinearLayout.LayoutParams(0, -2, 1));
    tela.addView(linha);

    video = new SurfaceView(this);
    video.getHolder().addCallback(this);
    aplicarTamanho();
    tela.addView(video, new LinearLayout.LayoutParams(-1, 0, 1));
    setContentView(tela);
  }

  private void aplicarTamanho() {
    int[] t = TAMANHOS[tamanho];
    video.getHolder().setFixedSize(t[0], t[1]);
    aviso.setText("Video " + t[0] + "x" + t[1]);
  }

  @Override
  public boolean dispatchKeyEvent(KeyEvent e) {
    if (e.getAction() == KeyEvent.ACTION_DOWN && e.getKeyCode() >= KeyEvent.KEYCODE_BUTTON_A) {
      aviso.setText("Tecla " + KeyEvent.keyCodeToString(e.getKeyCode()));
    }
    return super.dispatchKeyEvent(e);
  }

  @Override
  public void surfaceCreated(SurfaceHolder h) {
    desenhando = true;
    new Thread(this).start();
  }

  @Override
  public void surfaceChanged(SurfaceHolder h, int formato, int largura, int altura) {}

  @Override
  public void surfaceDestroyed(SurfaceHolder h) {
    desenhando = false;
  }

  @Override
  public void run() {
    Paint tinta = new Paint();
    for (int passo = 0; desenhando; passo++) {
      Canvas c = video.getHolder().lockCanvas();
      if (c == null) return;
      c.drawColor(Color.rgb(0, 40, 120));
      tinta.setColor(Color.WHITE);
      c.drawCircle((passo * 12) % c.getWidth(), c.getHeight() / 2f, c.getHeight() / 8f, tinta);
      tinta.setTextSize(c.getHeight() / 8f);
      c.drawText(c.getWidth() + "x" + c.getHeight(), c.getHeight() / 10f, c.getHeight() / 5f, tinta);
      video.getHolder().unlockCanvasAndPost(c);
      try {
        Thread.sleep(33);
      } catch (InterruptedException e) {
        return;
      }
    }
  }
}
