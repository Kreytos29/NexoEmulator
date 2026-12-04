package com.nexoemulator.launcher.ui

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class ThemesTest {
    @Test fun fourThemesRedAndPinkInDarkAndLight() =
        assertEquals(
            listOf("rojo_oscuro", "rojo_claro", "rosa_oscuro", "rosa_claro"),
            ThemeChoice.entries.map { it.key },
        )

    @Test fun savedKeyIsRestored() = assertEquals(ThemeChoice.ROSA_CLARO, ThemeChoice.fromKey("rosa_claro"))

    @Test fun unknownOrMissingKeyFallsBackToDarkRed() {
        assertEquals(ThemeChoice.ROJO_OSCURO, ThemeChoice.fromKey(null))
        assertEquals(ThemeChoice.ROJO_OSCURO, ThemeChoice.fromKey("azul"))
    }

    /** El texto tiene que leerse (WCAG AA 4.5:1) sobre el fondo y sobre las tarjetas de cada tema. */
    @Test fun textIsReadableInEveryTheme() {
        for (theme in ThemeChoice.entries) {
            val p = theme.palette
            for (bg in listOf(p.background, p.surface, p.surfaceHigh)) {
                assertTrue("${theme.key}: texto", Contrast.ratio(p.text, bg) >= 4.5)
            }
            assertTrue("${theme.key}: texto secundario", Contrast.ratio(p.textDim, p.background) >= 4.5)
            assertTrue("${theme.key}: acento", Contrast.ratio(p.accent, p.background) >= 3.0)
        }
    }

    @Test fun contrastOfBlackOnWhiteIs21() = assertEquals(21.0, Contrast.ratio(0xFF000000, 0xFFFFFFFF), 0.01)
}
