package com.nexoemulator.launcher.ui

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class WallpaperTest {
    @Test fun wallpaperUsesTheThemeGradient() {
        val p = ThemeChoice.ROSA_OSCURO.palette
        assertEquals(p.background to p.backgroundEnd, ThemeWallpaper.colors(ThemeChoice.ROSA_OSCURO))
    }

    @Test fun wallpaperIsReappliedOnlyWhenTheThemeChanges() {
        assertTrue(ThemeWallpaper.needsUpdate(applied = null, current = ThemeChoice.ROJO_OSCURO))
        assertFalse(ThemeWallpaper.needsUpdate(applied = "rojo_oscuro", current = ThemeChoice.ROJO_OSCURO))
        assertTrue(ThemeWallpaper.needsUpdate(applied = "rojo_oscuro", current = ThemeChoice.ROSA_CLARO))
    }
}
