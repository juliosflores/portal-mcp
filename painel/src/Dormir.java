package org.portalmcp.painel;

import android.app.*;
import android.content.*;
import android.media.AudioManager;
import android.view.KeyEvent;

/** Hora de dormir: manda "pausar" para o video ou a musica. Depois a tela apaga sozinha pelo tempo normal. */
public final class Dormir extends BroadcastReceiver {
    private static PendingIntent pedido(Context c){
        return PendingIntent.getBroadcast(c,1,new Intent(c,Dormir.class),
            PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);
    }
    static long quando(SharedPreferences p){
        long t=p.getLong("dormir",0);
        return t>System.currentTimeMillis()?t:0;
    }
    static void marcar(Context c,SharedPreferences p,int minutos){
        AlarmManager a=c.getSystemService(AlarmManager.class);
        a.cancel(pedido(c));
        long t=minutos==0?0:System.currentTimeMillis()+minutos*60_000L;
        if(t>0)a.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,t,pedido(c));
        p.edit().putLong("dormir",t).apply();
    }
    @Override public void onReceive(Context c,Intent i){
        AudioManager a=c.getSystemService(AudioManager.class);
        for(int acao:new int[]{KeyEvent.ACTION_DOWN,KeyEvent.ACTION_UP})
            a.dispatchMediaKeyEvent(new KeyEvent(acao,KeyEvent.KEYCODE_MEDIA_PAUSE));
        c.getSharedPreferences(Acesso.PREF,0).edit().putLong("dormir",0).apply();
    }
}
