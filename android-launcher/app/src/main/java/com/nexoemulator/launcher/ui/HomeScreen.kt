package com.nexoemulator.launcher.ui

import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyGridScope
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.nexoemulator.launcher.apps.AppEntry
import kotlinx.coroutines.delay
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@Composable
fun HomeScreen(
    apps: List<AppEntry>,
    icon: (AppEntry) -> Bitmap,
    onLaunch: (AppEntry) -> Unit,
    onAppInfo: (AppEntry) -> Unit,
    onUninstall: (AppEntry) -> Unit,
    onOpenSettings: () -> Unit,
) {
    val columns = GridLayout.columnsFor(LocalConfiguration.current.screenWidthDp)
    val games = apps.filter { it.isGame }
    val others = apps.filterNot { it.isGame }
    Column(Modifier.fillMaxSize().background(NexoColors.Background)) {
        TopBar(onOpenSettings)
        LazyVerticalGrid(
            columns = GridCells.Fixed(columns),
            horizontalArrangement = Arrangement.spacedBy(14.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
            modifier = Modifier.fillMaxSize().padding(horizontal = 24.dp),
        ) {
            if (games.isNotEmpty()) {
                section("Juegos")
                items(games, key = { "g:" + it.packageName + "/" + it.activityName }) { app ->
                    AppTile(app, icon(app), large = true, { onLaunch(app) }, { onAppInfo(app) }, { onUninstall(app) })
                }
            }
            section("Aplicaciones")
            items(others, key = { "a:" + it.packageName + "/" + it.activityName }) { app ->
                AppTile(app, icon(app), large = false, { onLaunch(app) }, { onAppInfo(app) }, { onUninstall(app) })
            }
        }
    }
}

private fun LazyGridScope.section(title: String) {
    item(span = { GridItemSpan(maxLineSpan) }, key = "section:$title") {
        Text(
            title,
            color = NexoColors.TextDim,
            fontSize = 14.sp,
            fontWeight = FontWeight.SemiBold,
            modifier = Modifier.padding(top = 18.dp, bottom = 2.dp),
        )
    }
}

@Composable
private fun TopBar(onOpenSettings: () -> Unit) {
    val time by produceState(initialValue = now()) {
        while (true) {
            value = now()
            delay(10_000)
        }
    }
    Row(
        verticalAlignment = Alignment.CenterVertically,
        modifier = Modifier.fillMaxWidth().padding(horizontal = 24.dp, vertical = 14.dp),
    ) {
        Text("NexoEmulator", color = NexoColors.Text, fontSize = 22.sp, fontWeight = FontWeight.Bold)
        Spacer(Modifier.weight(1f))
        Text(time, color = NexoColors.Text, fontSize = 18.sp)
        Spacer(Modifier.width(12.dp))
        TextButton(onClick = onOpenSettings) { Text("Ajustes", color = NexoColors.Accent) }
    }
}

private fun now(): String = SimpleDateFormat("HH:mm", Locale.getDefault()).format(Date())
