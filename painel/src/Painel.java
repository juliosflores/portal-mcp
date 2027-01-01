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
    Button botao, tela, vpn;
    static final int CURTO = 60_000, LONGO = 1_800_000;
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
        texto(raiz,"Controle pelo PC   /   0.4.0",15,CINZA,false);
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
        LinearLayout extras=new LinearLayout(this); raiz.addView(extras,new LinearLayout.LayoutParams(-1,-2));
        tela=extra(extras); tela.setOnClickListener(v -> mudarTela());
        vpn=extra(extras); vpn.setOnClickListener(v -> mudarVpn());
        texto(raiz,"Ações sensíveis também exigem sua confirmação no Windows.",15,CINZA,false);
    }
    Button extra(LinearLayout pai){
        Button b=new Button(this); b.setAllCaps(false); b.setTextSize(16); b.setTextColor(CLARO); b.setBackground(caixa(CARTAO));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,dp(48),1);
        lp.setMargins(dp(6),dp(10),dp(6),dp(4)); pai.addView(b,lp); return b;
    }
    int tempo(){ return android.provider.Settings.System.getInt(getContentResolver(),
        android.provider.Settings.System.SCREEN_OFF_TIMEOUT, CURTO); }
    void mudarTela(){
        if(!android.provider.Settings.System.canWrite(this)){
            Toast.makeText(this,"Permita uma vez e volte para cá.",Toast.LENGTH_LONG).show();
            startActivity(new android.content.Intent(android.provider.Settings.ACTION_MANAGE_WRITE_SETTINGS,
                android.net.Uri.parse("package:"+getPackageName())));
            return;
        }
        if(!android.provider.Settings.System.putInt(getContentResolver(),
            android.provider.Settings.System.SCREEN_OFF_TIMEOUT, tempo()>=LONGO?CURTO:LONGO))
            Toast.makeText(this,"O Android recusou a mudança.",Toast.LENGTH_LONG).show();
        atualizar();
    }
    boolean vpnLigada(){
        android.net.ConnectivityManager cm=getSystemService(android.net.ConnectivityManager.class);
        for(android.net.Network n:cm.getAllNetworks()){
            android.net.NetworkCapabilities c=cm.getNetworkCapabilities(n);
            if(c!=null&&c.hasTransport(android.net.NetworkCapabilities.TRANSPORT_VPN))return true;
        }
        return false;
    }
    // O Tailscale oferece estes dois comandos para outros apps. Entrar na conta continua sendo nele.
    void mudarVpn(){
        boolean ligar=!vpnLigada();
        if(getPackageManager().getLaunchIntentForPackage("com.tailscale.ipn")==null){
            Toast.makeText(this,"O Tailscale não está instalado.",Toast.LENGTH_LONG).show(); return;
        }
        sendBroadcast(new android.content.Intent("com.tailscale.ipn."+(ligar?"CONNECT_VPN":"DISCONNECT_VPN"))
            .setClassName("com.tailscale.ipn","com.tailscale.ipn.IPNReceiver"));
        vpn.setText(ligar?"Ligando o Tailscale…":"Desligando o Tailscale…");
        vpn.postDelayed(() -> {
            atualizar();
            if(vpnLigada()!=ligar)Toast.makeText(this,"Não mudou. Abra o Tailscale e confira a conta.",Toast.LENGTH_LONG).show();
        },6000);
    }
    @Override public void onStart(){super.onStart();prefs.registerOnSharedPreferenceChangeListener(mudou);atualizar();}
    @Override public void onStop(){prefs.unregisterOnSharedPreferenceChangeListener(mudou);super.onStop();}
    void atualizar(){
        boolean pausa=prefs.getBoolean("pausa",false);
        int cor=pausa?AMBAR:VERDE;
        estado.setText(pausa?"Pausado":"Permitido"); estado.setTextColor(cor);
        botao.setText(pausa?"Retomar acesso":"Pausar acesso"); botao.setBackground(caixa(cor));
        int ms=tempo();
        tela.setText(ms>=LONGO?"Tela acesa: "+ms/60000+" min":"Tela apaga em "+Math.max(1,ms/60000)+" min");
        tela.setTextColor(ms>=LONGO?VERDE:CLARO);
        boolean rede=vpnLigada();
        vpn.setText(rede?"VPN ligada (Tailscale)":"Ligar Tailscale"); vpn.setTextColor(rede?VERDE:CLARO);
        long t=prefs.getLong("quando",0);
        pedido.setText(prefs.getString("tipo","Sem pedidos"));
        horario.setText(t==0?"Aguardando o PC":new SimpleDateFormat("dd/MM  HH:mm:ss", Locale.ROOT).format(new Date(t))
            +(prefs.getBoolean("recusado",false)?"  ·  Bloqueado":"  ·  Permitido"));
    }
}
