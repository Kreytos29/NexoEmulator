package com.nexoemulator.launcher.apps

import android.content.pm.ApplicationInfo
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AppSortingTest {
    @Test fun gameCategoryCountsAsGame() =
        assertTrue(AppSorting.isGame(ApplicationInfo.CATEGORY_GAME, 0))

    @Test fun legacyGameFlagCountsAsGame() =
        assertTrue(AppSorting.isGame(ApplicationInfo.CATEGORY_UNDEFINED, ApplicationInfo.FLAG_IS_GAME))

    @Test fun otherAppIsNotGame() =
        assertFalse(AppSorting.isGame(ApplicationInfo.CATEGORY_PRODUCTIVITY, 0))

    @Test fun gamesFirstThenAlphabeticalIgnoringCaseAndAccents() {
        val apps = listOf(
            AppEntry("a", "A", "ajustes", false), AppEntry("z", "Z", "Zelda", true),
            AppEntry("d", "D", "Dragon Ball Legends", true), AppEntry("c", "C", "Cámara", false),
        )
        assertEquals(
            listOf("Dragon Ball Legends", "Zelda", "ajustes", "Cámara"),
            AppSorting.sortForHome(apps).map { it.label },
        )
    }

    @Test fun blankLabelFallsBackToPackageName() =
        assertEquals("com.ejemplo.app", AppSorting.displayLabel("  ", "com.ejemplo.app"))
}
