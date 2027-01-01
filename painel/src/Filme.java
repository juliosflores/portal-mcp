package org.portalmcp.painel;

import android.content.*;
import android.provider.Settings;

/** Modo filme: guarda os ajustes antes de mexer e devolve todos ao desligar, mesmo que o Portal reinicie no meio. */
public final class Filme extends BroadcastReceiver {
    static final String CRUNCHYROLL="com.crunchyroll.crunchyroid";
    private static final String VPN="com.tailscale.ipn";
    private static final String[] CHAVES={Settings.System.SCREEN_BRIGHTNESS_MODE,Settings.System.SCREEN_BRIGHTNESS,Settings.System.SCREEN_OFF_TIMEOUT};
    private static final int[] PADRAO={0,128,60_000};
    private static SharedPreferences prefs(Context c){return c.getSharedPreferences("filme",0);}

    static boolean ligado(Context c){return prefs(c).getBoolean("ligado",false);}
    static int brilho(Context c){return prefs(c).getInt("escolhido",50);}
    static void escolher(Context c,int n){prefs(c).edit().putInt("escolhido",n).apply();}
    /** O Tailscale foi pausado por causa do filme: volta junto. */
    static void pausouVpn(Context c,boolean sim){prefs(c).edit().putBoolean("vpn",sim).apply();}

    static boolean ligar(Context c,int minutos){
        SharedPreferences p=prefs(c);
        if(!p.getBoolean("ligado",false)){
            SharedPreferences.Editor e=p.edit().putBoolean("ligado",true);
            for(int i=0;i<3;i++)e.putInt(CHAVES[i],Settings.System.getInt(c.getContentResolver(),CHAVES[i],PADRAO[i]));
            if(!e.commit())return false; // sem copia guardada nao mexe em nada
        }
        if(aplicar(c,new int[]{0,Math.max(5,brilho(c)*255/100),minutos*60_000}))return true;
        desligar(c); return false;
    }
    /** So esquece a copia depois que tudo voltou. */
    static boolean desligar(Context c){
        SharedPreferences p=prefs(c);
        if(p.getBoolean("ligado",false)){
            int[] antes=new int[3];
            for(int i=0;i<3;i++)antes[i]=p.getInt(CHAVES[i],PADRAO[i]);
            if(!aplicar(c,antes))return false;
        }
        if(p.getBoolean("vpn",false))c.sendBroadcast(new Intent(VPN+".CONNECT_VPN").setClassName(VPN,VPN+".IPNReceiver"));
        return p.edit().putBoolean("ligado",false).putBoolean("vpn",false).commit();
    }
    private static boolean aplicar(Context c,int[] valores){
        boolean certo=true;
        try{for(int i=0;i<3;i++)certo&=Settings.System.putInt(c.getContentResolver(),CHAVES[i],valores[i]);}
        catch(SecurityException e){return false;}
        return certo;
    }
    @Override public void onReceive(Context c,Intent i){
        if(Intent.ACTION_BOOT_COMPLETED.equals(i.getAction()))desligar(c);
    }
}
