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
        assertFalse(ThemeWallpaper.needsUpdate(ThemeWallpaper.stamp(ThemeChoice.ROJO_OSCURO), ThemeChoice.ROJO_OSCURO))
        assertTrue(ThemeWallpaper.needsUpdate(ThemeWallpaper.stamp(ThemeChoice.ROJO_OSCURO), ThemeChoice.ROSA_CLARO))
    }

    @Test fun oldSmallWallpapersAreRedone() =  // los de la primera versión cubrían solo el ancho de entonces
        assertTrue(ThemeWallpaper.needsUpdate(applied = "rojo_oscuro", current = ThemeChoice.ROJO_OSCURO))

    @Test fun wallpaperCoversAnyWindowSize() {
        assertEquals(2560, ThemeWallpaper.sidePx(908, 1038))
        assertEquals(3000, ThemeWallpaper.sidePx(3000, 1200))
    }
}
