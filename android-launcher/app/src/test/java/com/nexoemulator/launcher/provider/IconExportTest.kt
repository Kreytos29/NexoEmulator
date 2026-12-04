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
