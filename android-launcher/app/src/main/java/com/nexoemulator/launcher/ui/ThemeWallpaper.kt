package com.nexoemulator.launcher.ui

import android.app.WallpaperManager
import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.Shader

/**
 * Fondo de pantalla de Android con los colores del tema. Al arrancar, Android muestra unos
 * segundos su pantalla provisional (FallbackHome), que solo enseña el fondo de pantalla: con el
 * fondo de LineageOS parecía el launcher viejo. Así se ve con el estilo de NexoEmulator.
 */
object ThemeWallpaper {
    fun colors(theme: ThemeChoice): Pair<Long, Long> = theme.palette.background to theme.palette.backgroundEnd

    /** Marca guardada al aplicar: tema + versión (la 1 cubría solo el ancho de la ventana de entonces). */
    fun stamp(theme: ThemeChoice): String = "${theme.key}@2"

    fun needsUpdate(applied: String?, current: ThemeChoice): Boolean = applied != stamp(current)

    /** Lado del fondo (cuadrado): cubre la ventana de Waydroid aunque luego se agrande o gire. */
    fun sidePx(width: Int, height: Int): Int = maxOf(width, height, 2560)

    /** Pone el fondo (sistema y bloqueo). Llamar fuera del hilo principal. */
    fun apply(context: Context, theme: ThemeChoice) {
        val metrics = context.resources.displayMetrics
        val width = sidePx(metrics.widthPixels, metrics.heightPixels)
        val height = width
        val (top, bottom) = colors(theme)
        val bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
        val paint = Paint().apply {
            shader = LinearGradient(0f, 0f, 0f, height.toFloat(), top.toInt(), bottom.toInt(), Shader.TileMode.CLAMP)
        }
        Canvas(bitmap).drawRect(0f, 0f, width.toFloat(), height.toFloat(), paint)
        WallpaperManager.getInstance(context)
            .setBitmap(bitmap, null, true, WallpaperManager.FLAG_SYSTEM or WallpaperManager.FLAG_LOCK)
    }
}
