package com.nexoemulator.launcher

import android.os.ParcelFileDescriptor
import androidx.test.platform.app.InstrumentationRegistry
import com.nexoemulator.launcher.install.ApkInstaller
import com.nexoemulator.launcher.install.InstallResult
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

/** Instala de verdad el APK de prueba (sin el diálogo de Android: se usa la identidad de shell). */
class ApkInstallerTest {
    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val dummyPackage = "com.nexoemulator.dummy"
    private val dummyApk by lazy { instrumentation.context.assets.open("dummy.apk").use { it.readBytes() } }

    @Before fun setUp() {
        shell("pm uninstall $dummyPackage")
        instrumentation.uiAutomation.adoptShellPermissionIdentity()
    }

    @After fun tearDown() {
        instrumentation.uiAutomation.dropShellPermissionIdentity()
        shell("pm uninstall $dummyPackage")
    }

    @Test fun installsASingleApk() {
        val result = ApkInstaller(instrumentation.targetContext).installBlocking("prueba.apk") { ByteArrayInputStream(dummyApk) }
        assertEquals(InstallResult.Success(dummyPackage), result)
        assertTrue(shell("pm path $dummyPackage").contains("base.apk"))
    }

    @Test fun installsTheApksInsideAnXapk() {
        val zip = ByteArrayOutputStream().also { out ->
            ZipOutputStream(out).use { z ->
                z.putNextEntry(ZipEntry("manifest.json")); z.write("{}".toByteArray()); z.closeEntry()
                z.putNextEntry(ZipEntry("base.apk")); z.write(dummyApk); z.closeEntry()
                z.putNextEntry(ZipEntry("icon.png")); z.write(byteArrayOf(1, 2, 3)); z.closeEntry()
            }
        }.toByteArray()
        val result = ApkInstaller(instrumentation.targetContext).installBlocking("prueba.xapk") { ByteArrayInputStream(zip) }
        assertEquals(InstallResult.Success(dummyPackage), result)
    }

    @Test fun rejectsFilesThatAreNotApps() {
        val result = ApkInstaller(instrumentation.targetContext).installBlocking("foto.png") { ByteArrayInputStream(byteArrayOf(1)) }
        assertTrue(result is InstallResult.Failure)
    }

    private fun shell(command: String): String =
        ParcelFileDescriptor.AutoCloseInputStream(instrumentation.uiAutomation.executeShellCommand(command))
            .use { it.readBytes().decodeToString() }
}
