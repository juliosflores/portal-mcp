package org.portalmcp.painel;

import android.app.Activity;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.*;
import android.view.*;
import android.widget.*;

/** Cores, caixas e textos usados nas duas telas. O contorno claro mostra o foco para quem navega pelo controle. */
final class Visual {
    // Branco, preto fosco e o azul da luz do controle, como o proprio Portal.
    static final int FUNDO=0xff05070c, CARTAO=0xd9141923, CARTAO_ATIVO=0xe60b3d86, AZUL=0xff4da3ff, AMBAR=0xffffc36d,
        CLARO=0xffffffff, CINZA=0xffb4bfd0, BORDA=0x26ffffff;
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
        return new RippleDrawable(ColorStateList.valueOf(0x554da3ff),s,null);
    }
    /** Quem esta em foco cresce um pouco, como nos menus de console. */
    void destaque(View alvo){
        alvo.setFocusable(true); alvo.setClickable(true);
        alvo.setOnFocusChangeListener((x,foco) -> x.animate().scaleX(foco?1.03f:1).scaleY(foco?1.03f:1).setDuration(120).start());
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
        // Lado a lado e centralizado, a margem de cima empurraria o botao para fora da fila e ele sairia cortado.
        if(pai instanceof LinearLayout&&((LinearLayout)pai).getOrientation()==LinearLayout.HORIZONTAL){if(pai.getChildCount()>0)lp.leftMargin=dp(14);}
        else lp.topMargin=dp(10);
        b.setMinimumHeight(dp(altura)); pai.addView(b,lp); return b;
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
