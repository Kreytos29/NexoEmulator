package com.nexoemulator.launcher.ui

import android.graphics.Bitmap
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.nexoemulator.launcher.apps.AppEntry

/** Ajustes del launcher: tema y qué apps se muestran (y cuáles son juegos). */
@Composable
fun SettingsScreen(
    apps: List<AppEntry>, // todas, con las marcas de juego ya aplicadas
    hidden: Set<String>,
    icon: (AppEntry) -> Bitmap,
    theme: ThemeChoice,
    onThemeChange: (ThemeChoice) -> Unit,
    onVisibleChange: (AppEntry, Boolean) -> Unit,
    onGameChange: (AppEntry, Boolean) -> Unit,
    onAndroidSettings: () -> Unit,
    onClose: () -> Unit,
) {
    val p = LocalPalette.current
    LazyColumn(
        verticalArrangement = Arrangement.spacedBy(8.dp),
        modifier = Modifier
            .fillMaxSize()
            .background(Brush.verticalGradient(listOf(p.background.toColor(), p.backgroundEnd.toColor())))
            .padding(horizontal = 24.dp),
    ) {
        item {
            Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(vertical = 14.dp)) {
                TextButton(onClick = onClose) { Text("← Volver", color = p.accent.toColor()) }
                Spacer(Modifier.width(8.dp))
                Text("Ajustes", color = p.text.toColor(), fontSize = 22.sp, fontWeight = FontWeight.Bold)
                Spacer(Modifier.weight(1f))
                TextButton(onClick = onAndroidSettings) { Text("Ajustes de Android", color = p.accent.toColor()) }
            }
        }
        item { SectionTitle("Tema") }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                ThemeChoice.entries.forEach { choice ->
                    FilterChip(
                        selected = choice == theme,
                        onClick = { onThemeChange(choice) },
                        label = { Text(choice.title) },
                    )
                }
            }
        }
        item { SectionTitle("Apps en la pantalla de inicio") }
        items(apps, key = { it.packageName + "/" + it.activityName }) { app ->
            Row(
                verticalAlignment = Alignment.CenterVertically,
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(14.dp))
                    .background(p.surface.toColor())
                    .padding(horizontal = 14.dp, vertical = 10.dp),
            ) {
                Image(icon(app).asImageBitmap(), null, Modifier.size(40.dp).clip(RoundedCornerShape(10.dp)))
                Spacer(Modifier.width(14.dp))
                Column(Modifier.weight(1f)) {
                    Text(app.label, color = p.text.toColor(), fontSize = 15.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    Text(app.packageName, color = p.textDim.toColor(), fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
                Text("Juego", color = p.textDim.toColor(), fontSize = 13.sp)
                Spacer(Modifier.width(6.dp))
                Switch(checked = app.isGame, onCheckedChange = { onGameChange(app, it) })
                Spacer(Modifier.width(18.dp))
                Text("Mostrar", color = p.textDim.toColor(), fontSize = 13.sp)
                Spacer(Modifier.width(6.dp))
                Switch(
                    checked = app.packageName !in hidden,
                    onCheckedChange = { onVisibleChange(app, it) },
                    modifier = Modifier.testTag("mostrar:${app.packageName}"),
                )
            }
        }
        item { Spacer(Modifier.size(24.dp)) }
    }
}

@Composable
private fun SectionTitle(text: String) {
    Text(
        text,
        color = LocalPalette.current.textDim.toColor(),
        fontSize = 14.sp,
        fontWeight = FontWeight.SemiBold,
        modifier = Modifier.padding(top = 12.dp, bottom = 2.dp),
    )
}
