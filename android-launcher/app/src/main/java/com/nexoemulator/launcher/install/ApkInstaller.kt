package com.nexoemulator.launcher.install

import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageInstaller
import java.io.InputStream
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.zip.ZipInputStream

sealed interface InstallResult {
    data class Success(val packageName: String) : InstallResult
    data class Failure(val message: String) : InstallResult
}

/**
 * Instala un .apk o un paquete .xapk/.apks/.apkm (varios APK en un ZIP) con el instalador de
 * Android. Android muestra su diálogo «¿Instalar?»; mientras, este hilo espera el resultado.
 * Llamar fuera del hilo principal.
 */
class ApkInstaller(private val context: Context) {

    fun installBlocking(fileName: String, open: () -> InputStream): InstallResult {
        val kind = ApkFiles.kind(fileName)
            ?: return InstallResult.Failure("«$fileName» no es una app de Android (.apk, .xapk, .apks o .apkm).")
        val installer = context.packageManager.packageInstaller
        val sessionId = installer.createSession(PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL))
        val session = installer.openSession(sessionId)
        try {
            val parts = open().use { input ->
                if (kind == ApkFiles.Kind.APK) {
                    writePart(session, "base.apk", input)
                    1
                } else {
                    writeBundle(session, input)
                }
            }
            if (parts == 0) {
                session.abandon()
                return InstallResult.Failure("El paquete no tiene ningún APK.")
            }
            return commitAndWait(session, sessionId)
        } catch (e: Exception) {
            session.abandon()
            return InstallResult.Failure("No se pudo leer el archivo: ${e.message ?: e.javaClass.simpleName}")
        } finally {
            session.close()
        }
    }

    private fun writeBundle(session: PackageInstaller.Session, input: InputStream): Int {
        var parts = 0
        ZipInputStream(input).use { zip ->
            while (true) {
                val entry = zip.nextEntry ?: break
                if (!entry.isDirectory && ApkFiles.isSplitEntry(entry.name)) {
                    writePart(session, ApkFiles.partName(entry.name), zip)
                    parts++
                }
            }
        }
        return parts
    }

    private fun writePart(session: PackageInstaller.Session, name: String, input: InputStream) {
        session.openWrite(name, 0, -1).use { out ->
            input.copyTo(out)
            session.fsync(out)
        }
    }

    private fun commitAndWait(session: PackageInstaller.Session, sessionId: Int): InstallResult {
        val action = "${context.packageName}.INSTALL_RESULT.$sessionId"
        val done = CountDownLatch(1)
        var result: InstallResult = InstallResult.Failure("Android no respondió a tiempo.")
        val receiver = object : BroadcastReceiver() {
            override fun onReceive(ctx: Context, intent: Intent) {
                val status = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)
                when (status) {
                    PackageInstaller.STATUS_PENDING_USER_ACTION -> {
                        // Android pide confirmación: se muestra su diálogo y se sigue esperando.
                        @Suppress("DEPRECATION")
                        val confirm = intent.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)
                        confirm?.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)?.let(ctx::startActivity)
                    }
                    PackageInstaller.STATUS_SUCCESS -> {
                        result = InstallResult.Success(intent.getStringExtra(PackageInstaller.EXTRA_PACKAGE_NAME) ?: "")
                        done.countDown()
                    }
                    else -> {
                        result = InstallResult.Failure(
                            ApkFiles.reason(status, intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE)),
                        )
                        done.countDown()
                    }
                }
            }
        }
        context.registerReceiver(receiver, IntentFilter(action), Context.RECEIVER_NOT_EXPORTED)
        try {
            val pending = PendingIntent.getBroadcast(
                context, sessionId, Intent(action).setPackage(context.packageName),
                PendingIntent.FLAG_MUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
            )
            session.commit(pending.intentSender)
            done.await(10, TimeUnit.MINUTES) // el usuario puede tardar en confirmar
        } finally {
            context.unregisterReceiver(receiver)
        }
        return result
    }
}
