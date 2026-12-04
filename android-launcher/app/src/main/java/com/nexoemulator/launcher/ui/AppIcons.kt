package com.nexoemulator.launcher.ui

import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.util.LruCache
import androidx.core.graphics.drawable.toBitmap

/** Íconos de las apps como bitmap, con caché. Si una app no tiene ícono usable, el de Android. */
class AppIcons(private val pm: PackageManager, private val sizePx: Int) {
    private val cache = LruCache<String, Bitmap>(200)

    fun get(packageName: String): Bitmap = cache.get(packageName) ?: load(packageName).also { cache.put(packageName, it) }

    private fun load(packageName: String): Bitmap {
        val drawable = try {
            pm.getApplicationIcon(packageName)
        } catch (_: PackageManager.NameNotFoundException) {
            pm.defaultActivityIcon
        }
        return try {
            drawable.toBitmap(sizePx, sizePx)
        } catch (_: RuntimeException) {
            pm.defaultActivityIcon.toBitmap(sizePx, sizePx)
        }
    }
}
