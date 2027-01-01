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
    static final int FUNDO=0xff05070c, CARTAO=0xd9141923, CARTAO_ATIVO=0xf00f4cae, AZUL=0xff4da3ff, AMBAR=0xffffc36d,
        CLARO=0xffffffff, CINZA=0xffb4bfd0, BORDA=0x26ffffff;
    final Activity tela;
    Visual(Activity a){tela=a;}

    int dp(float n){return Math.round(n*tela.getResources().getDisplayMetrics().density);}
    GradientDrawable forma(int cor,int borda,float largura,float raio){
        GradientDrawable d=new GradientDrawable();
        d.setColor(cor); d.setCornerRadius(dp(raio)); d.setStroke(dp(largura),borda); return d;
    }
    private static int mistura(int cor,int com,float q,int alfa){
        int r=0; for(int b=0;b<24;b+=8)r|=Math.round(((cor>>b)&255)*(1-q)+((com>>b)&255)*q)<<b;
        return r|Math.min(255,alfa)<<24;
    }
    /** Luz vindo de cima: o botao branco escurece embaixo, os outros clareiam em cima. */
    private GradientDrawable relevo(int cor,int borda,float largura,float raio,boolean apertado){
        int a=cor>>>24; boolean clara=a>200&&(cor&255)>150&&(cor>>8&255)>150;
        int cima=clara?cor:mistura(cor,CLARO,.12f,a+14), baixo=clara?mistura(cor,0x7f9ccc,.28f,a):cor;
        GradientDrawable d=forma(cor,borda,largura,raio); d.setOrientation(GradientDrawable.Orientation.TOP_BOTTOM);
        d.setColors(apertado?new int[]{baixo,baixo}:new int[]{cima,baixo}); return d;
    }
    Drawable cartao(){return relevo(CARTAO,BORDA,1,22,false);}
    Drawable tocavel(int cor,float raio){
        StateListDrawable s=new StateListDrawable();
        boolean ativo=cor==CARTAO_ATIVO; int borda=ativo?0xff6fc0ff:BORDA;
        s.addState(new int[]{android.R.attr.state_pressed},relevo(cor,AZUL,2,raio,true));
        s.addState(new int[]{android.R.attr.state_focused},relevo(cor,CLARO,3,raio,false));
        s.addState(new int[]{},relevo(cor,borda,ativo?1.6f:1,raio,false));
        return new RippleDrawable(ColorStateList.valueOf(0x554da3ff),s,null);
    }
    private static android.animation.Animator escala(float n,int ms){
        return android.animation.ObjectAnimator.ofPropertyValuesHolder((Object)null,android.animation.PropertyValuesHolder.ofFloat("scaleX",n),android.animation.PropertyValuesHolder.ofFloat("scaleY",n)).setDuration(ms);
    }
    private static android.animation.StateListAnimator movimento(){
        android.animation.StateListAnimator a=new android.animation.StateListAnimator();
        a.addState(new int[]{android.R.attr.state_pressed},escala(.97f,70));
        a.addState(new int[]{android.R.attr.state_focused},escala(1.03f,120));
        a.addState(new int[]{},escala(1,140)); return a;
    }
    /** O ImageSpan do Android aumenta a linha e empurra o texto para baixo; este so ocupa largura. */
    private static final class Icone extends android.text.style.ReplacementSpan {
        private final Drawable d; Icone(Drawable d){this.d=d;}
        @Override public int getSize(android.graphics.Paint p,CharSequence s,int a,int b,android.graphics.Paint.FontMetricsInt fm){if(fm!=null)p.getFontMetricsInt(fm); return d.getBounds().width();}
        @Override public void draw(android.graphics.Canvas c,CharSequence s,int a,int b,float x,int topo,int y,int fundo,android.graphics.Paint p){
            android.graphics.Paint.FontMetrics m=p.getFontMetrics();
            c.save(); c.translate(x,y+(m.ascent+m.descent)/2-d.getBounds().height()/2f); d.draw(c); c.restore();
        }
    }
    /** Icone e texto juntos no meio do botao. Chamar sempre no lugar de setText. */
    void rotulo(Button b,int icone,String s){rotulo(b,icone,s,b.getCurrentTextColor());}
    private void rotulo(Button b,int icone,String s,int tinta){
        String igual=icone+" "+b.getCurrentTextColor(); // o mesmo nome pode trocar de desenho, como tocar e parar
        if(s.contentEquals(b.getContentDescription()==null?"":b.getContentDescription())&&igual.equals(b.getTag()))return;
        Drawable d=tela.getDrawable(icone).mutate(); d.setTint(tinta); d.setBounds(0,0,dp(22),dp(22));
        android.text.SpannableString t=new android.text.SpannableString("i  "+s);
        t.setSpan(new Icone(d),0,1,0);
        b.setText(t); b.setContentDescription(s); b.setTag(igual);
    }
    /** Botao de canto, do tamanho do texto. */
    Button pequeno(ViewGroup pai,int icone,String s,View.OnClickListener o){
        Button b=botao(pai,0x332f7fe6,CLARO,44); b.setBackground(tocavel(0x332f7fe6,22)); b.getLayoutParams().width=-2;
        b.setPadding(dp(18),0,dp(22),0); rotulo(b,icone,s,0xff8fc7ff); b.setOnClickListener(o); return b;
    }
    /** Botao redondo so com o desenho. */
    ImageButton redondo(ViewGroup pai,int icone,String nome,View.OnClickListener o){
        ImageButton b=new ImageButton(tela); b.setImageResource(icone); b.setColorFilter(CLARO); b.setScaleType(ImageView.ScaleType.FIT_CENTER);
        b.setBackground(tocavel(0x1fffffff,22)); b.setPadding(dp(11),dp(11),dp(11),dp(11)); b.setContentDescription(nome); b.setStateListAnimator(movimento());
        b.setOnClickListener(o); pai.addView(b,new LinearLayout.LayoutParams(dp(44),dp(44))); return b;
    }
    /** Seta no canto esquerdo, antes do titulo. */
    void voltar(ViewGroup pai){
        ((LinearLayout.LayoutParams)redondo(pai,R.drawable.i_voltar,Fala.t("Voltar","Back"),x -> tela.finish()).getLayoutParams()).rightMargin=dp(16);
    }
    /** Quem esta em foco cresce um pouco, como nos menus de console. */
    void destaque(View alvo){
        alvo.setFocusable(true); alvo.setClickable(true);
        alvo.setStateListAnimator(movimento());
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
        b.setStateListAnimator(movimento()); b.setMinHeight(0);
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
            int teclado=Math.max(0,i.getInsets(WindowInsets.Type.ime()).bottom-m.bottom);
            if(teclado!=rolagem.getPaddingBottom()){rolagem.setPadding(0,0,0,teclado); if(teclado>0)rolagem.post(() -> rolagem.smoothScrollTo(0,corpo.getHeight()));}
            corpo.setPadding(dp(28)+m.left,dp(10)+m.top,dp(28)+m.right,dp(10)+m.bottom);
            return WindowInsets.CONSUMED;
        });
        return corpo;
    }
    private Toast ultimo;
    /** O aviso novo tira o anterior: em fila, ele falaria do modo que ja foi trocado. */
    void aviso(String s){if(ultimo!=null)ultimo.cancel(); ultimo=Toast.makeText(tela,s,Toast.LENGTH_LONG); ultimo.show();}
}
