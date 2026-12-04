package com.nexoemulator.launcher.ui

/** Cuántas columnas caben según el ancho de la ventana de Waydroid. */
object GridLayout {
    const val MIN_TILE_WIDTH_DP = 140

    fun columnsFor(widthDp: Int): Int = maxOf(2, widthDp / MIN_TILE_WIDTH_DP)
}
