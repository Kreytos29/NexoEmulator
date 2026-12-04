package com.nexoemulator.launcher.apps

import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager

/** Las apps con ícono de inicio instaladas en Android, ya ordenadas para la pantalla de inicio. */
class AppCatalog(private val context: Context) {
    fun load(): List<AppEntry> {
        val pm = context.packageManager
        val intent = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        val entries = pm.queryIntentActivities(intent, PackageManager.ResolveInfoFlags.of(0))
            .mapNotNull { info ->
                val activity = info.activityInfo ?: return@mapNotNull null
                if (activity.packageName == context.packageName) return@mapNotNull null
                val app = activity.applicationInfo
                AppEntry(
                    packageName = activity.packageName,
                    activityName = activity.name,
                    label = AppSorting.displayLabel(info.loadLabel(pm)?.toString(), activity.packageName),
                    isGame = AppSorting.isGame(app.category, app.flags),
                )
            }
            .distinctBy { it.packageName to it.activityName }
        return AppSorting.sortForHome(entries)
    }
}
