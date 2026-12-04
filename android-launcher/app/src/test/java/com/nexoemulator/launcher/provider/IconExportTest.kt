package com.nexoemulator.launcher.provider

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class IconExportTest {
    @Test fun extractsPackage() =
        assertEquals("com.bandainamcoent.dblegends_ww", IconExport.pathPackage("/icon/com.bandainamcoent.dblegends_ww"))

    @Test fun rejectsTraversal() = assertNull(IconExport.pathPackage("/icon/../apps"))

    @Test fun rejectsExtraSegments() = assertNull(IconExport.pathPackage("/icon/a/b"))

    @Test fun rejectsEmpty() = assertNull(IconExport.pathPackage("/icon/"))

    @Test fun iconsAre192px() = assertEquals(192, IconExport.targetSizePx())
}

class ProviderRulesTest {
    @Test fun onlyReadModeIsAllowed() {
        org.junit.Assert.assertTrue(IconExport.allowsMode("r"))
        for (mode in listOf("w", "rw", "rwt", "wa")) org.junit.Assert.assertFalse(mode, IconExport.allowsMode(mode))
    }

    @Test fun providerRowsUseTheUserGameMarks() {
        val apps = listOf(
            com.nexoemulator.launcher.apps.AppEntry("com.emu", "A", "Emulador", false),
            com.nexoemulator.launcher.apps.AppEntry("com.dbl", "A", "DBL", true),
        )
        val prefs = com.nexoemulator.launcher.apps.HomePrefs(markedGames = setOf("com.emu"), unmarkedGames = setOf("com.dbl"))
        assertEquals(listOf("com.emu" to 1, "com.dbl" to 0), AppsProvider.rows(apps, prefs).map { it[0] to it[3] })
    }
}
