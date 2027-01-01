package org.portalmcp.painel;

import android.content.SharedPreferences;
import android.service.quicksettings.*;

/** Botao nos ajustes rapidos: pausa ou libera o MCP de dentro de qualquer app ou jogo. */
public final class Atalho extends TileService {
    private SharedPreferences prefs(){return getSharedPreferences(Acesso.PREF,0);}
    @Override public void onStartListening(){mostrar();}
    @Override public void onClick(){
        // Vale o que o botao mostrava: o prazo pode ter vencido com o painel aberto.
        boolean pausar=getQsTile()==null||getQsTile().getState()==Tile.STATE_ACTIVE;
        Runnable acao=() -> {Acesso.mudar(prefs(),pausar,0);mostrar();};
        // Com a tela bloqueada so pausa; liberar exige destravar.
        if(!pausar&&isLocked())unlockAndRun(acao); else acao.run();
    }
    private void mostrar(){
        Tile t=getQsTile();
        if(t==null)return;
        boolean pausa=Acesso.pausado(prefs());
        t.setLabel("Portal MCP"); t.setSubtitle(pausa?Fala.t("Pausado","Paused"):Fala.t("Permitido","Allowed"));
        t.setState(pausa?Tile.STATE_INACTIVE:Tile.STATE_ACTIVE); t.updateTile();
    }
}
