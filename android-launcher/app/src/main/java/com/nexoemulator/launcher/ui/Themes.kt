package com.nexoemulator.launcher.ui

import kotlin.math.pow

/** Colores de un tema en ARGB (0xAARRGGBB), sin depender de Compose para poder probarlos. */
data class Palette(
    val background: Long,
    val backgroundEnd: Long, // el fondo es un degradado de arriba (background) a abajo (backgroundEnd)
    val surface: Long,
    val surfaceHigh: Long,
    val accent: Long,
    val onAccent: Long,
    val text: Long,
    val textDim: Long,
    val isLight: Boolean,
)

/** Temas elegidos por Andrew: rojo y negro, rosa oscuro y negro, y sus versiones claras. */
enum class ThemeChoice(val key: String, val title: String, val palette: Palette) {
    ROJO_OSCURO(
        "rojo_oscuro", "Rojo oscuro",
        Palette(0xFF0A0A0B, 0xFF1C0B0D, 0xFF18111A, 0xFF2A1418, 0xFFE53935, 0xFFFFFFFF, 0xFFF6EDEE, 0xFFC2A7AB, false),
    ),
    ROJO_CLARO(
        "rojo_claro", "Rojo claro",
        Palette(0xFFFFF6F6, 0xFFFFE4E4, 0xFFFFFFFF, 0xFFFFE0E0, 0xFFC62828, 0xFFFFFFFF, 0xFF1A0D0F, 0xFF6B4E52, true),
    ),
    ROSA_OSCURO(
        "rosa_oscuro", "Rosa oscuro",
        Palette(0xFF0B090B, 0xFF1D0A17, 0xFF1A1119, 0xFF2D1427, 0xFFE0407E, 0xFFFFFFFF, 0xFFF7ECF2, 0xFFC4A4B6, false),
    ),
    ROSA_CLARO(
        "rosa_claro", "Rosa claro",
        Palette(0xFFFFF5F9, 0xFFFCE2EE, 0xFFFFFFFF, 0xFFFBDDEA, 0xFFAD1457, 0xFFFFFFFF, 0xFF1C0D15, 0xFF6E4F60, true),
    );

    companion object {
        val DEFAULT = ROJO_OSCURO
        fun fromKey(key: String?): ThemeChoice = entries.firstOrNull { it.key == key } ?: DEFAULT
    }
}

/** Contraste WCAG entre dos colores ARGB (1 a 21). */
object Contrast {
    fun ratio(a: Long, b: Long): Double {
        val (light, dark) = listOf(luminance(a), luminance(b)).sortedDescending()
        return (light + 0.05) / (dark + 0.05)
    }

    private fun luminance(argb: Long): Double {
        fun channel(shift: Int): Double {
            val c = ((argb shr shift) and 0xFF) / 255.0
            return if (c <= 0.03928) c / 12.92 else ((c + 0.055) / 1.055).pow(2.4)
        }
        return 0.2126 * channel(16) + 0.7152 * channel(8) + 0.0722 * channel(0)
    }
}
