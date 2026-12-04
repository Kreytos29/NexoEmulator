package com.nexoemulator.launcher.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

/** Tema oscuro base. El estilo definitivo lo decide Andrew (Task 5). */
object NexoColors {
    val Background = Color(0xFF0E1116)
    val Surface = Color(0xFF1A1F29)
    val SurfaceHigh = Color(0xFF242B38)
    val Accent = Color(0xFF7C5CFF)
    val Text = Color(0xFFE8EAF0)
    val TextDim = Color(0xFF9AA3B5)
}

@Composable
fun NexoTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = NexoColors.Accent,
            background = NexoColors.Background,
            surface = NexoColors.Surface,
            onBackground = NexoColors.Text,
            onSurface = NexoColors.Text,
        ),
        content = content,
    )
}
