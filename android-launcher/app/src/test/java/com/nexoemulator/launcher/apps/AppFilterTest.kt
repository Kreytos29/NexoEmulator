package com.nexoemulator.launcher.apps

import org.junit.Assert.assertEquals
import org.junit.Test

class AppFilterTest {
    private val dbl = AppEntry("com.dbl", "A", "DB LEGENDS", true)
    private val files = AppEntry("com.files", "A", "Files", false)
    private val emu = AppEntry("com.emu", "A", "Emulador NES", false)

    @Test fun hiddenAppsDoNotShow() =
        assertEquals(listOf("DB LEGENDS"), AppFilter.visible(listOf(dbl, files), HomePrefs(hidden = setOf("com.files"))).map { it.label })

    @Test fun userCanMarkAnAppAsGame() {
        val result = AppFilter.visible(listOf(files, emu, dbl), HomePrefs(markedGames = setOf("com.emu")))
        assertEquals(listOf("DB LEGENDS" to true, "Emulador NES" to true, "Files" to false), result.map { it.label to it.isGame })
    }

    @Test fun userCanUnmarkAGame() =
        assertEquals(listOf(false), AppFilter.visible(listOf(dbl), HomePrefs(unmarkedGames = setOf("com.dbl"))).map { it.isGame })

    @Test fun settingsListShowsHiddenAppsToo() =
        assertEquals(2, AppFilter.all(listOf(dbl, files), HomePrefs(hidden = setOf("com.files"))).size)
}
