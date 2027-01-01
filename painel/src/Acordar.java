package org.portalmcp.painel;

import android.app.Activity;
import android.os.Bundle;

/** Recebe no lugar dos outros apps o aviso de "controle ligado", que o Portal repete a cada vez que acorda, e sai sem mostrar nada. */
public final class Acordar extends Activity {
    @Override public void onCreate(Bundle b){super.onCreate(b); finish();}
}
