package org.portalmcp.painel;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/**
 * Portugues e ingles ficam lado a lado no codigo. Os outros idiomas vem de idiomas/XX.txt, uma linha "ingles=>traducao"
 * por texto. Sem arquivo ou sem a linha, vale o ingles.
 */
final class Fala {
    private static String lido=""; private static Map<String,String> textos=Collections.emptyMap();
    private static String idioma(){return Locale.getDefault().getLanguage();}
    static boolean pt(){return idioma().equals("pt");}
    static String t(String portugues,String ingles){
        if(pt())return portugues;
        String s=tabela().get(ingles); return s==null?ingles:s;
    }
    private static synchronized Map<String,String> tabela(){
        String qual=idioma();
        if(qual.equals(lido))return textos;
        Map<String,String> m=new HashMap<>();
        InputStream dentro=qual.matches("[a-z]{2,3}")?Fala.class.getResourceAsStream("/idiomas/"+qual+".txt"):null;
        if(dentro!=null)try(BufferedReader r=new BufferedReader(new InputStreamReader(dentro,StandardCharsets.UTF_8))){
            for(String l;(l=r.readLine())!=null;){
                int i=l.indexOf("=>"); if(i>0)m.put(l.substring(0,i).replace("\\n","\n"),l.substring(i+2).replace("\\n","\n"));
            }
        }catch(IOException e){m.clear();}
        textos=m; lido=qual; return m;
    }
    /** O historico guarda o tipo em portugues; so a tela muda. */
    static String tipo(String s){
        switch(s){
            case "Texto Unicode": return t("Texto Unicode","Unicode text");
            case "Consulta": return t("Consulta","Query");
            case "Controle da tela": return t("Controle da tela","Screen control");
            case "Aplicativos": return t("Aplicativos","Apps");
            case "Transferência": return t("Transferência","File transfer");
            case "Abrir o jogo": return t("Abrir o jogo","Open the game");
            case "Ajuste do app": return t("Ajuste do app","App setting");
            case "Sistema": return t("Sistema","System");
            default: return s;
        }
    }
}
