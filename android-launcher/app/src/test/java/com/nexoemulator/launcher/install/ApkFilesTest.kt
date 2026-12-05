package com.nexoemulator.launcher.install

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ApkFilesTest {
    @Test fun kindByName() {
        assertEquals(ApkFiles.Kind.APK, ApkFiles.kind("Juego.APK"))
        assertEquals(ApkFiles.Kind.BUNDLE, ApkFiles.kind("juego.xapk"))
        assertEquals(ApkFiles.Kind.BUNDLE, ApkFiles.kind("juego.apks"))
        assertEquals(ApkFiles.Kind.BUNDLE, ApkFiles.kind("juego.apkm"))
        assertNull(ApkFiles.kind("foto.png"))
        assertNull(ApkFiles.kind(null))
    }

    @Test fun splitApksInsideABundleAreInstalled() {
        assertTrue(ApkFiles.isSplitEntry("base.apk"))
        assertTrue(ApkFiles.isSplitEntry("config.arm64_v8a.apk"))
        assertTrue(ApkFiles.isSplitEntry("splits/base-master.apk"))
    }

    @Test fun otherBundleEntriesAreSkipped() {
        assertFalse(ApkFiles.isSplitEntry("standalones/standalone-x86.apk")) // APK completos alternativos (bundletool)
        assertFalse(ApkFiles.isSplitEntry("icon.png"))
        assertFalse(ApkFiles.isSplitEntry("manifest.json"))
        assertFalse(ApkFiles.isSplitEntry("Android/obb/com.juego/main.obb"))
        assertFalse(ApkFiles.isSplitEntry("splits/"))
    }

    @Test fun sessionPartNameIsTheFileName() =
        assertEquals("base-master.apk", ApkFiles.partName("splits/base-master.apk"))

    @Test fun bundleObbIsDetected() =
        assertTrue(ApkFiles.isObbEntry("Android/obb/com.juego/main.1.com.juego.obb"))

    @Test fun readableReasons() {
        val incompatible = android.content.pm.PackageInstaller.STATUS_FAILURE_INCOMPATIBLE
        val aborted = android.content.pm.PackageInstaller.STATUS_FAILURE_ABORTED
        assertTrue(ApkFiles.reason(incompatible, "INSTALL_FAILED_NO_MATCHING_ABIS: x").contains("procesador"))
        assertTrue(ApkFiles.reason(incompatible, "INSTALL_FAILED_OLDER_SDK").contains("Android"))
        assertEquals("Instalación cancelada.", ApkFiles.reason(aborted, null))
        assertTrue(ApkFiles.reason(1, "algo raro").contains("algo raro"))
    }
}
