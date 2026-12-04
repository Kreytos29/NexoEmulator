package com.nexoemulator.launcher.provider

import android.content.ContentProvider
import android.content.ContentValues
import android.database.Cursor
import android.database.MatrixCursor
import android.graphics.Bitmap
import android.net.Uri
import android.os.ParcelFileDescriptor
import com.nexoemulator.launcher.apps.AppCatalog
import com.nexoemulator.launcher.apps.AppEntry
import com.nexoemulator.launcher.apps.AppFilter
import com.nexoemulator.launcher.apps.HomePrefs
import com.nexoemulator.launcher.apps.HomePrefsStore
import com.nexoemulator.launcher.ui.AppIcons
import java.io.FileNotFoundException
import kotlin.concurrent.thread

/**
 * Le da a la app del PC (por ADB) la lista de apps y sus íconos:
 *
 *   adb shell content query --uri content://com.nexoemulator.launcher.apps/apps
 *   adb shell content read  --uri content://com.nexoemulator.launcher.apps/icon/<paquete> > icono.png
 *
 * Protegido con android.permission.DUMP: lo tiene `adb shell`, no las apps normales.
 */
class AppsProvider : ContentProvider() {
    private val icons by lazy { AppIcons(context!!.packageManager, IconExport.targetSizePx()) }

    override fun onCreate(): Boolean = true

    override fun query(uri: Uri, projection: Array<out String>?, selection: String?, selectionArgs: Array<out String>?, sortOrder: String?): Cursor {
        if (uri.path != "/apps") throw IllegalArgumentException("URI desconocida: $uri")
        val cursor = MatrixCursor(COLUMNS)
        val prefs = HomePrefsStore(context!!).state.value
        rows(AppCatalog(context!!).load(), prefs).forEach(cursor::addRow)
        return cursor
    }

    override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor {
        if (!IconExport.allowsMode(mode)) throw FileNotFoundException("Solo lectura: $uri")
        val packageName = IconExport.pathPackage(uri.path ?: "") ?: throw FileNotFoundException("Ruta inválida: $uri")
        val (read, write) = ParcelFileDescriptor.createPipe()
        thread(name = "nexo-icon-$packageName") {
            ParcelFileDescriptor.AutoCloseOutputStream(write).use { out ->
                icons.get(packageName).compress(Bitmap.CompressFormat.PNG, 100, out)
            }
        }
        return read
    }

    override fun getType(uri: Uri): String? = if (uri.path?.startsWith("/icon/") == true) "image/png" else null
    override fun insert(uri: Uri, values: ContentValues?): Uri? = throw UnsupportedOperationException()
    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?): Int = throw UnsupportedOperationException()
    override fun update(uri: Uri, values: ContentValues?, selection: String?, selectionArgs: Array<out String>?): Int = throw UnsupportedOperationException()

    companion object {
        val COLUMNS = arrayOf("package", "activity", "label", "is_game")

        /** Filas de la lista, con las marcas de «Juego» del usuario (las apps ocultas también salen). */
        fun rows(apps: List<AppEntry>, prefs: HomePrefs): List<Array<Any>> =
            AppFilter.all(apps, prefs).map { arrayOf(it.packageName, it.activityName, it.label, if (it.isGame) 1 else 0) }
    }
}
