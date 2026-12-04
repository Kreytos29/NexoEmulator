package com.nexoemulator.launcher.apps

/** Una app que se puede abrir desde la pantalla de inicio. */
data class AppEntry(
    val packageName: String,
    val activityName: String,
    val label: String,
    val isGame: Boolean,
)
