package org.portalmcp.painel;

import android.content.SharedPreferences;
import java.util.*;

/** Regra de acesso e historico curto. Guarda so o tipo do pedido, nunca o conteudo. */
final class Acesso {
    static final String PREF="painel";
    private static final int MAXIMO=12;

    static boolean pausado(SharedPreferences p){
        long ate=p.getLong("ate",0);
        return p.getBoolean("pausa",false) || (ate>0 && System.currentTimeMillis()>=ate);
    }
    static boolean mudar(SharedPreferences p,boolean pausar,long ate){
        return p.edit().putBoolean("pausa",pausar).putLong("ate",pausar?0:ate).commit();
    }
    /** Cada linha: hora|tipo|recusado|vezes. Pedidos iguais em seguida viram uma linha so. */
    static synchronized void registrar(SharedPreferences p,String tipo,boolean recusado){
        long agora=System.currentTimeMillis();
        List<String[]> linhas=historico(p);
        int vezes=1;
        if(!linhas.isEmpty()){
            String[] u=linhas.get(0);
            if(u[1].equals(tipo)&&u[2].equals(recusado?"1":"0")&&agora-Long.parseLong(u[0])<120_000){
                vezes=Math.min(999,Integer.parseInt(u[3])+1); linhas.remove(0);
            }
        }
        linhas.add(0,new String[]{""+agora,tipo,recusado?"1":"0",""+vezes});
        StringBuilder s=new StringBuilder();
        for(String[] l:linhas.subList(0,Math.min(MAXIMO,linhas.size())))s.append(String.join("|",l)).append('\n');
        p.edit().putString("historico",s.toString()).putLong("quando",agora)
            .putString("tipo",tipo).putBoolean("recusado",recusado).apply();
    }
    static List<String[]> historico(SharedPreferences p){
        List<String[]> r=new ArrayList<>();
        for(String s:p.getString("historico","").split("\n")){
            String[] c=s.split("\\|");
            if(c.length==4&&c[0].matches("\\d{1,15}")&&c[3].matches("\\d{1,3}"))r.add(c);
        }
        return r;
    }
}
