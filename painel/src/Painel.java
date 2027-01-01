package org.portalmcp.painel;

import android.app.Activity;
import android.content.SharedPreferences;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.view.*;
import android.widget.*;
import java.text.SimpleDateFormat;
import java.util.*;

public final class Painel extends Activity {
    static final int FUNDO=0xff091424, CARTAO=0xff142840, VERDE=0xff55e3cb, AMBAR=0xffffc36d,
        CLARO=0xfff4f9ff, CINZA=0xffb3c8df;
    SharedPreferences prefs;
    TextView estado, pedido, horario;
    Button botao;
    final SharedPreferences.OnSharedPreferenceChangeListener mudou = (p,k) -> atualizar();

    int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    GradientDrawable caixa(int cor){
        GradientDrawable d=new GradientDrawable();
        d.setColor(cor); d.setCornerRadius(dp(18)); return d;
    }
    TextView texto(LinearLayout pai,String valor,int tamanho,int cor,boolean forte){
        TextView t=new TextView(this);
        t.setText(valor); t.setTextSize(tamanho); t.setTextColor(cor);
        if(forte)t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setPadding(0,dp(4),0,dp(4)); pai.addView(t); return t;
    }
    LinearLayout bloco(LinearLayout pai){
        LinearLayout b=new LinearLayout(this); b.setOrientation(LinearLayout.VERTICAL);
        b.setPadding(dp(24),dp(20),dp(24),dp(20)); b.setBackground(caixa(CARTAO));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,1);
        lp.setMargins(dp(6),dp(12),dp(6),dp(12)); pai.addView(b,lp); return b;
    }
    @Override public void onCreate(Bundle saved){
        super.onCreate(saved);
        prefs=getSharedPreferences(Canal.PREF,0);
        getWindow().setStatusBarColor(FUNDO); getWindow().setNavigationBarColor(FUNDO);
        ScrollView scroll=new ScrollView(this); scroll.setFillViewport(true); scroll.setBackgroundColor(FUNDO);
        LinearLayout raiz=new LinearLayout(this); raiz.setOrientation(LinearLayout.VERTICAL);
        raiz.setGravity(Gravity.CENTER_VERTICAL); raiz.setPadding(dp(36),dp(24),dp(36),dp(24));
        scroll.addView(raiz); setContentView(scroll);
        texto(raiz,"Portal MCP",30,CLARO,true);
        texto(raiz,"Controle pelo PC   /   0.3.1",15,CINZA,false);
        LinearLayout linha=new LinearLayout(this); raiz.addView(linha,new LinearLayout.LayoutParams(-1,-2));
        LinearLayout a=bloco(linha), b=bloco(linha);
        texto(a,"ACESSO DO MCP",13,CINZA,true);
        estado=texto(a,"",28,VERDE,true);
        botao=new Button(this); botao.setAllCaps(false); botao.setTextSize(17); botao.setTextColor(FUNDO);
        a.addView(botao,new LinearLayout.LayoutParams(-1,dp(56)));
        botao.setOnClickListener(v -> {
            boolean alvo=!prefs.getBoolean("pausa",false);
            if(!prefs.edit().putBoolean("pausa",alvo).commit())
                Toast.makeText(this,"Falha ao salvar. Confira antes de sair.",Toast.LENGTH_LONG).show();
            atualizar();
        });
        texto(b,"ÚLTIMO PEDIDO",13,CINZA,true);
        pedido=texto(b,"",22,CLARO,true); horario=texto(b,"",16,CINZA,false);
        texto(raiz,"A pausa bloqueia novos pedidos do MCP. Não interrompe ações em andamento nem desliga o ADB.",15,CINZA,false);
        Button treino = new Button(this);
        treino.setText("Treino de botões, analógicos e texto"); treino.setAllCaps(false); treino.setTextColor(CLARO);
        treino.setBackground(caixa(CARTAO));
        treino.setOnClickListener(v -> startActivity(new android.content.Intent(this,Treino.class)));
        raiz.addView(treino,new LinearLayout.LayoutParams(-1,dp(48)));
        texto(raiz,"Ações sensíveis também exigem sua confirmação no Windows.",15,CINZA,false);
    }
    @Override public void onStart(){super.onStart();prefs.registerOnSharedPreferenceChangeListener(mudou);atualizar();}
    @Override public void onStop(){prefs.unregisterOnSharedPreferenceChangeListener(mudou);super.onStop();}
    void atualizar(){
        boolean pausa=prefs.getBoolean("pausa",false);
        int cor=pausa?AMBAR:VERDE;
        estado.setText(pausa?"Pausado":"Permitido"); estado.setTextColor(cor);
        botao.setText(pausa?"Retomar acesso":"Pausar acesso"); botao.setBackground(caixa(cor));
        long t=prefs.getLong("quando",0);
        pedido.setText(prefs.getString("tipo","Sem pedidos"));
        horario.setText(t==0?"Aguardando o PC":new SimpleDateFormat("dd/MM  HH:mm:ss", Locale.ROOT).format(new Date(t))
            +(prefs.getBoolean("recusado",false)?"  ·  Bloqueado":"  ·  Permitido"));
    }
}
