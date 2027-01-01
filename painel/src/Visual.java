package org.portalmcp.painel;

import android.app.Activity;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.*;
import android.view.*;
import android.widget.*;

/** Cores, caixas e textos usados nas duas telas. O contorno claro mostra o foco para quem navega pelo controle. */
final class Visual {
    static final int FUNDO=0xff091424, CARTAO=0xd9142840, CARTAO_ATIVO=0xe6174a55, VERDE=0xff55e3cb, AMBAR=0xffffc36d,
        CLARO=0xfff4f9ff, CINZA=0xffb3c8df, BORDA=0x3355e3cb;
    final Activity tela;
    Visual(Activity a){tela=a;}

    int dp(float n){return Math.round(n*tela.getResources().getDisplayMetrics().density);}
    GradientDrawable forma(int cor,int borda,float largura,float raio){
        GradientDrawable d=new GradientDrawable();
        d.setColor(cor); d.setCornerRadius(dp(raio)); d.setStroke(dp(largura),borda); return d;
    }
    Drawable cartao(){return forma(CARTAO,BORDA,1,22);}
    Drawable tocavel(int cor,float raio){
        StateListDrawable s=new StateListDrawable();
        s.addState(new int[]{android.R.attr.state_focused},forma(cor,CLARO,3,raio));
        s.addState(new int[]{},forma(cor,BORDA,1,raio));
        return new RippleDrawable(ColorStateList.valueOf(0x4455e3cb),s,null);
    }
    LinearLayout caixa(boolean vertical){
        LinearLayout l=new LinearLayout(tela);
        l.setOrientation(vertical?LinearLayout.VERTICAL:LinearLayout.HORIZONTAL); return l;
    }
    TextView texto(ViewGroup pai,String valor,float tamanho,int cor,boolean forte){
        TextView t=new TextView(tela);
        t.setText(valor); t.setTextSize(tamanho); t.setTextColor(cor);
        if(forte)t.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        if(pai!=null)pai.addView(t);
        return t;
    }
    ImageView icone(ViewGroup pai,int id,int cor,int lado){
        ImageView i=new ImageView(tela);
        i.setImageResource(id); i.setColorFilter(cor);
        i.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        pai.addView(i,new LinearLayout.LayoutParams(dp(lado),dp(lado))); return i;
    }
    Button botao(ViewGroup pai,int cor,int letra,int altura){
        Button b=new Button(tela);
        b.setAllCaps(false); b.setTextSize(16); b.setTextColor(letra); b.setBackground(tocavel(cor,16));
        b.setStateListAnimator(null); b.setMinHeight(0);
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);
        lp.topMargin=dp(10); b.setMinimumHeight(dp(altura)); pai.addView(b,lp); return b;
    }
    /** Fundo com a arte por baixo das barras e rolagem caso a letra do aparelho esteja grande. */
    LinearLayout pagina(){
        Window w=tela.getWindow();
        FrameLayout tudo=new FrameLayout(tela);
        ImageView arte=new ImageView(tela);
        arte.setImageResource(R.drawable.fundo); arte.setScaleType(ImageView.ScaleType.CENTER_CROP);
        arte.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        tudo.setBackgroundColor(FUNDO); tudo.addView(arte,new FrameLayout.LayoutParams(-1,-1));
        ScrollView rolagem=new ScrollView(tela);
        rolagem.setFillViewport(true); rolagem.setVerticalScrollBarEnabled(false);
        LinearLayout corpo=caixa(true);
        rolagem.addView(corpo,new FrameLayout.LayoutParams(-1,-2)); tudo.addView(rolagem,new FrameLayout.LayoutParams(-1,-1));
        tela.setContentView(tudo);
        w.setDecorFitsSystemWindows(false);
        w.setStatusBarColor(0); w.setNavigationBarColor(0); w.setNavigationBarContrastEnforced(false);
        tudo.setOnApplyWindowInsetsListener((v,i) -> {
            android.graphics.Insets m=i.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
            corpo.setPadding(dp(28)+m.left,dp(10)+m.top,dp(28)+m.right,dp(10)+m.bottom);
            return WindowInsets.CONSUMED;
        });
        return corpo;
    }
    void aviso(String s){Toast.makeText(tela,s,Toast.LENGTH_LONG).show();}
}
