package com.nexoemulator.launcher

import android.os.ParcelFileDescriptor
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.After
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
