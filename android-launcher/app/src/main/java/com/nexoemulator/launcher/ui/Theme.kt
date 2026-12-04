package com.nexoemulator.launcher.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

/** El tema elegido, disponible para toda la pantalla. */
val LocalPalette = staticCompositionLocalOf { ThemeChoice.DEFAULT.palette }

fun Long.toColor(): Color = Color(this.toInt())

@Composable
fun NexoTheme(theme: ThemeChoice, content: @Composable () -> Unit) {
    val p = theme.palette
    val base = if (p.isLight) lightColorScheme() else darkColorScheme()
    val scheme = base.copy(
        primary = p.accent.toColor(),
        onPrimary = p.onAccent.toColor(),
        background = p.background.toColor(),
        surface = p.surfaceHigh.toColor(),
        surfaceContainer = p.surfaceHigh.toColor(),
        onBackground = p.text.toColor(),
        onSurface = p.text.toColor(),
    )
    CompositionLocalProvider(LocalPalette provides p) {
        MaterialTheme(colorScheme = scheme, content = content)
    }
}
