package com.nexoemulator.launcher.ui

import android.content.Context
import android.view.KeyEvent
import android.widget.FrameLayout

/**
 * Contenedor de la pantalla de inicio que se queda con F11 antes que nadie.
 *
 * En Waydroid, F11 hace que la ventana intente pasar a «ventana libre» (lo decide la propia
 * ventana de Android, antes de que la tecla llegue a la app). La pantalla de inicio no puede y
 * el launcher se cerraba con «This activity is currently not freeform-enabled». La etapa
 * «previa al teclado en pantalla» (dispatchKeyEventPreIme) llega antes que eso.
 */
class KeyGuardLayout(context: Context) : FrameLayout(context) {
    init {
        isFocusable = true
        isFocusableInTouchMode = true
    }

    override fun dispatchKeyEventPreIme(event: KeyEvent): Boolean =
        if (event.keyCode == KeyEvent.KEYCODE_F11) true else super.dispatchKeyEventPreIme(event)
}
