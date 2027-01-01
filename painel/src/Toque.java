package org.portalmcp.painel;

import android.app.Activity;
import android.graphics.*;
import android.os.Bundle;
import android.view.*;
import android.widget.*;

/** Teste da tela: cada quadrado acende quando o dedo passa. O que ficar escuro nao sentiu o toque. */
public final class Toque extends Activity {
    private static final int COLUNAS=16, LINHAS=8;
    private Visual v; private TextView placar;

    private final class Grade extends View {
        private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG); private final boolean[] tocou=new boolean[COLUNAS*LINHAS];
        private final android.util.SparseArray<PointF> dedos=new android.util.SparseArray<>(); private int mais;
        Grade(){super(Toque.this);}
        private void marcar(float x,float y){
            int c=(int)(x*COLUNAS/getWidth()), l=(int)(y*LINHAS/getHeight());
            if(c>=0&&c<COLUNAS&&l>=0&&l<LINHAS)tocou[l*COLUNAS+c]=true;
        }
        void limpar(){java.util.Arrays.fill(tocou,false); mais=0; mostrar(0,0); invalidate();}
        @Override public boolean onTouchEvent(MotionEvent e){
            int a=e.getActionMasked();
            if(a==MotionEvent.ACTION_DOWN)getParent().requestDisallowInterceptTouchEvent(true); // a pagina rolaria junto
            for(int i=0;i<e.getPointerCount();i++){
                // Entre dois eventos o dedo anda: sem o historico sobrariam falhas que nao existem.
                for(int h=0;h<e.getHistorySize();h++)marcar(e.getHistoricalX(i,h),e.getHistoricalY(i,h));
                marcar(e.getX(i),e.getY(i)); dedos.put(e.getPointerId(i),new PointF(e.getX(i),e.getY(i)));
            }
            mais=Math.max(mais,e.getPointerCount());
            if(a==MotionEvent.ACTION_UP||a==MotionEvent.ACTION_CANCEL)dedos.clear();
            else if(a==MotionEvent.ACTION_POINTER_UP)dedos.remove(e.getPointerId(e.getActionIndex()));
            int n=0; for(boolean b:tocou)if(b)n++;
            mostrar(n,mais); invalidate(); return true;
        }
        @Override protected void onDraw(Canvas c){
            float w=getWidth()/(float)COLUNAS, h=getHeight()/(float)LINHAS, m=v.dp(2), r=v.dp(6);
            p.setStyle(Paint.Style.FILL);
            for(int i=0;i<tocou.length;i++){
                float x=i%COLUNAS*w, y=i/COLUNAS*h; p.setColor(tocou[i]?0xcc2f7fe0:0x1affffff); c.drawRoundRect(x+m,y+m,x+w-m,y+h-m,r,r,p);
            }
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(v.dp(3)); p.setColor(Visual.CLARO);
            for(int i=0;i<dedos.size();i++)c.drawCircle(dedos.valueAt(i).x,dedos.valueAt(i).y,v.dp(34),p);
        }
    }

    @Override public void onCreate(Bundle b){
        super.onCreate(b); v=new Visual(this); LinearLayout p=v.pagina();
        LinearLayout topo=v.caixa(false); topo.setGravity(Gravity.CENTER_VERTICAL); p.addView(topo);
        v.icone(topo,R.drawable.i_tela,Visual.CLARO,30);
        v.texto(topo,Fala.t("Testar o toque","Test the touchscreen"),26,Visual.CLARO,false).setPadding(v.dp(12),0,0,0);
        topo.addView(new Space(this),new LinearLayout.LayoutParams(0,1,1));
        placar=v.texto(topo,"",15,Visual.CINZA,false);
        Grade g=new Grade();
        v.pequeno(topo,R.drawable.i_alvo,Fala.t("Recomeçar","Start over"),x -> g.limpar());
        v.pequeno(topo,R.drawable.i_sair,Fala.t("Sair","Exit"),x -> finish());
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,0,1); lp.topMargin=v.dp(12); g.setMinimumHeight(v.dp(260)); p.addView(g,lp);
        mostrar(0,0);
    }
    private void mostrar(int n,int dedos){
        int de=COLUNAS*LINHAS;
        placar.setText(n==0?Fala.t("Passe o dedo por todos os quadrados","Drag a finger over every square"):n*100/de+Fala.t("% da área     Dedos juntos: ","% of the area     Fingers at once: ")+dedos);
    }
}
