package org.portalmcp.painel;

import android.content.SharedPreferences;
import android.service.quicksettings.*;

/** Botao nos ajustes rapidos: pausa ou libera o MCP de dentro de qualquer app ou jogo. */
public final class Atalho extends TileService {
    private SharedPreferences prefs(){return getSharedPreferences(Acesso.PREF,0);}
    @Override public void onStartListening(){mostrar();}
    @Override public void onClick(){
        // Com a tela bloqueada so pausa; liberar exige destravar.
        if(Acesso.pausado(prefs())&&isLocked())unlockAndRun(() -> {Acesso.mudar(prefs(),false,0);mostrar();});
        else {Acesso.mudar(prefs(),!Acesso.pausado(prefs()),0);mostrar();}
    }
    private void mostrar(){
        Tile t=getQsTile();
        if(t==null)return;
        boolean pausa=Acesso.pausado(prefs());
        t.setLabel("Portal MCP"); t.setSubtitle(pausa?"Pausado":"Permitido");
        t.setState(pausa?Tile.STATE_INACTIVE:Tile.STATE_ACTIVE); t.updateTile();
    }
}
