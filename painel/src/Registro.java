package org.portalmcp.painel;

import android.app.job.*;
import android.content.*;
import android.os.BatteryManager;
import java.util.*;
import java.util.concurrent.TimeUnit;

/** Anota o nivel da bateria de 15 em 15 minutos, para o grafico das ultimas 24 horas. Fica so no Portal. */
public final class Registro extends JobService {
    private static final int TRABALHO=1, MAXIMO=100;
    static void ligar(Context c){
        JobScheduler j=c.getSystemService(JobScheduler.class);
        if(j.getPendingJob(TRABALHO)==null)j.schedule(new JobInfo.Builder(TRABALHO,new ComponentName(c,Registro.class))
            .setPeriodic(TimeUnit.MINUTES.toMillis(15)).setPersisted(true).build());
        anotar(c);
    }
    static synchronized void anotar(Context c){
        Intent i=c.registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        if(i==null)return;
        SharedPreferences p=c.getSharedPreferences("bateria",0);
        List<long[]> l=ler(p); long agora=System.currentTimeMillis()/60_000;
        if(!l.isEmpty()&&agora-l.get(l.size()-1)[0]<10&&agora>=l.get(l.size()-1)[0])return;
        l.add(new long[]{agora,i.getIntExtra("level",0)*100/Math.max(1,i.getIntExtra("scale",100)),i.getIntExtra("plugged",0)!=0?1:0});
        StringBuilder s=new StringBuilder();
        for(long[] n:l.subList(Math.max(0,l.size()-MAXIMO),l.size()))s.append(n[0]).append('|').append(n[1]).append('|').append(n[2]).append('\n');
        p.edit().putString("niveis",s.toString()).apply();
    }
    /** Minuto, nivel e carregando (1 ou 0), do mais antigo ao mais novo, so das ultimas 24 horas. */
    static List<long[]> ler(SharedPreferences p){
        List<long[]> r=new ArrayList<>(); long agora=System.currentTimeMillis()/60_000;
        for(String s:p.getString("niveis","").split("\n")){
            if(!s.matches("\\d{1,12}\\|\\d{1,3}\\|[01]"))continue;
            String[] c=s.split("\\|"); long t=Long.parseLong(c[0]);
            if(t<=agora&&agora-t<=1440)r.add(new long[]{t,Long.parseLong(c[1]),Long.parseLong(c[2])});
        }
        return r;
    }
    @Override public boolean onStartJob(JobParameters p){anotar(this);return false;}
    @Override public boolean onStopJob(JobParameters p){return false;}
}
