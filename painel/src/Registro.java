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
        avisarCarga(c,i);
        SharedPreferences p=c.getSharedPreferences("bateria",0);
        List<long[]> l=ler(p); long agora=System.currentTimeMillis()/60_000;
        if(!l.isEmpty()&&agora-l.get(l.size()-1)[0]<10&&agora>=l.get(l.size()-1)[0])return;
        l.add(new long[]{agora,i.getIntExtra("level",0)*100/Math.max(1,i.getIntExtra("scale",100)),i.getIntExtra("plugged",0)!=0?1:0,c.getSystemService(android.os.PowerManager.class).isInteractive()?1:0});
        StringBuilder s=new StringBuilder();
        for(long[] n:l.subList(Math.max(0,l.size()-MAXIMO),l.size()))s.append(n[0]).append('|').append(n[1]).append('|').append(n[2]).append(n[3]<0?"":"|"+n[3]).append('\n');
        p.edit().putString("niveis",s.toString()).apply();
    }
    /** Minuto, nivel, carregando (1 ou 0) e tela acesa (1, 0 ou -1 se nao anotado), do mais antigo ao mais novo, so das ultimas 24 horas. */
    static List<long[]> ler(SharedPreferences p){
        List<long[]> r=new ArrayList<>(); long agora=System.currentTimeMillis()/60_000;
        for(String s:p.getString("niveis","").split("\n")){
            if(!s.matches("\\d{1,12}\\|\\d{1,3}\\|[01](\\|[01])?"))continue;
            String[] c=s.split("\\|"); long t=Long.parseLong(c[0]);
            if(t<=agora&&agora-t<=1440)r.add(new long[]{t,Long.parseLong(c[1]),Long.parseLong(c[2]),c.length>3?Long.parseLong(c[3]):-1});
        }
        return r;
    }
    /** Queda por hora com a tela apagada e fora da tomada. -1 enquanto nao juntar uma hora assim. */
    static double espera(List<long[]> l){
        long minutos=0,queda=0;
        for(int i=1;i<l.size();i++){
            long[] a=l.get(i-1),b=l.get(i);
            if(a[2]!=0||b[2]!=0||a[3]!=0||b[3]!=0||b[1]>a[1])continue;
            minutos+=b[0]-a[0]; queda+=a[1]-b[1];
        }
        return minutos<60?-1:queda*60.0/minutos;
    }
    /** Um aviso por carga, ao passar de 80% na tomada. Confere junto com o grafico, entao pode atrasar uns minutos. */
    private static void avisarCarga(Context c,Intent i){
        SharedPreferences p=c.getSharedPreferences("bateria",0);
        int nivel=i.getIntExtra("level",0)*100/Math.max(1,i.getIntExtra("scale",100)); boolean passou=i.getIntExtra("plugged",0)!=0&&nivel>=80;
        if(!passou){if(p.getBoolean("avisou80",false))p.edit().putBoolean("avisou80",false).apply(); return;}
        if(!p.getBoolean("aviso80",false)||p.getBoolean("avisou80",false))return;
        android.app.NotificationManager n=c.getSystemService(android.app.NotificationManager.class);
        n.createNotificationChannel(new android.app.NotificationChannel("carga",Fala.t("Bateria","Battery"),android.app.NotificationManager.IMPORTANCE_DEFAULT));
        n.notify(80,new android.app.Notification.Builder(c,"carga").setSmallIcon(R.drawable.i_bateria).setAutoCancel(true)
            .setContentTitle(Fala.t("Bateria em ","Battery at ")+nivel+"%").setContentText(Fala.t("Pode tirar da tomada.","You can unplug it.")).build());
        p.edit().putBoolean("avisou80",true).apply();
    }
    @Override public boolean onStartJob(JobParameters p){anotar(this);return false;}
    @Override public boolean onStopJob(JobParameters p){return false;}
}
