package com.nexoemulator.launcher

import android.os.ParcelFileDescriptor
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.hasScrollAction
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test

@OptIn(ExperimentalTestApi::class)
class HomeScreenTest {
    @get:Rule val rule = createAndroidComposeRule<HomeActivity>()

    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val dummyLabel = "Prueba NexoEmulator"
    private val dummyPackage = "com.nexoemulator.dummy"

    @After fun cleanUp() {
        shell("pm uninstall $dummyPackage")
    }

    @Test fun showsInstalledSettingsApp() {
        val pm = instrumentation.targetContext.packageManager
        val label = pm.getApplicationInfo("com.android.settings", 0).loadLabel(pm).toString()
        rule.waitUntilAtLeastOneExists(hasText(label), 5_000)
    }

    @Test fun refreshesWhenPackageInstalled() {
        shell("pm uninstall $dummyPackage")
        installDummy()
        rule.waitUntilAtLeastOneExists(hasText(dummyLabel), 5_000)
        shell("pm uninstall $dummyPackage")
        rule.waitUntilDoesNotExist(hasText(dummyLabel), 5_000)
    }

    @Test fun homeHasAnInstallApkButton() {
        rule.waitUntilAtLeastOneExists(hasText("Instalar APK"), 5_000)
    }

    @Test fun hidingAnAppInSettingsRemovesItFromHome() {
        shell("pm uninstall $dummyPackage")
        installDummy()
        rule.waitUntilAtLeastOneExists(hasText(dummyLabel), 5_000)
        rule.onNodeWithText("Ajustes").performClick()
        rule.onNode(hasScrollAction()).performScrollToNode(hasTestTag("mostrar:$dummyPackage"))
        rule.onNodeWithTag("mostrar:$dummyPackage").performClick()
        rule.onNodeWithText("← Volver").performClick()
        rule.waitUntilAtLeastOneExists(hasText("Aplicaciones"), 5_000)
        rule.waitUntilDoesNotExist(hasText(dummyLabel), 5_000)
    }

    /**
     * En Waydroid, F11 intenta pasar la ventana a «ventana libre»; siendo la pantalla de inicio
     * (tipo HOME) no puede y el launcher se cerraba. Se prueba sobre el home real, abierto con la
     * tecla Inicio: si se cierra, muere este mismo proceso y la prueba falla.
     */
    @Test fun f11DoesNotCrashHome() {
        val pid = android.os.Process.myPid()
        shell("cmd package set-home-activity com.nexoemulator.launcher/.HomeActivity")
        shell("input keyevent KEYCODE_HOME")
        Thread.sleep(1_500)
        shell("input keyevent KEYCODE_F11")
        Thread.sleep(2_000)
        assertEquals(pid.toString(), shell("pidof com.nexoemulator.launcher").trim())
    }

    /** Instala el APK de prueba (assets) pasándoselo a `pm install` por la entrada estándar. */
    private fun installDummy() {
        val bytes = instrumentation.context.assets.open("dummy.apk").use { it.readBytes() }
        val fds = instrumentation.uiAutomation.executeShellCommandRw("pm install -S ${bytes.size}")
        ParcelFileDescriptor.AutoCloseOutputStream(fds[1]).use { it.write(bytes) }
        val result = ParcelFileDescriptor.AutoCloseInputStream(fds[0]).use { it.readBytes().decodeToString() }
        check("Success" in result) { "pm install falló: $result" }
    }

    private fun shell(command: String): String =
        ParcelFileDescriptor.AutoCloseInputStream(instrumentation.uiAutomation.executeShellCommand(command))
            .use { it.readBytes().decodeToString() }
}
