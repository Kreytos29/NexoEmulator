package com.nexoemulator.launcher.ui

import org.junit.Assert.assertEquals
import org.junit.Test

class GridLayoutTest {
    @Test fun narrowWindowGetsAtLeastTwoColumns() = assertEquals(2, GridLayout.columnsFor(200))
    @Test fun sharedScreenWaydroidWindow() = assertEquals(4, GridLayout.columnsFor(682)) // 908 px a 213 dpi
    @Test fun fullHdLandscape() = assertEquals(10, GridLayout.columnsFor(1442)) // 1920 px a 213 dpi
}
