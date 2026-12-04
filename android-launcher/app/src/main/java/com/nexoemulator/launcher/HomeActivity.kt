package com.nexoemulator.launcher

import android.content.ComponentName
import android.content.Intent
import android.content.pm.LauncherApps
import android.net.Uri
import android.os.Bundle
import android.os.Process
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.compose.setContent
import androidx.activity.viewModels
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.nexoemulator.launcher.apps.AppEntry
import com.nexoemulator.launcher.apps.AppsViewModel
import com.nexoemulator.launcher.ui.AppIcons
import com.nexoemulator.launcher.ui.HomeScreen
import com.nexoemulator.launcher.ui.NexoTheme

/** Pantalla de inicio (HOME) de Waydroid. */
class HomeActivity : ComponentActivity() {
    private val viewModel: AppsViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // En la pantalla de inicio, Atrás no hace nada (no se cierra el launcher).
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() = Unit
        })
        val iconSizePx = (72 * resources.displayMetrics.density).toInt()
        setContent {
            val apps by viewModel.apps.collectAsStateWithLifecycle()
            val icons = remember { AppIcons(packageManager, iconSizePx) }
            NexoTheme {
                HomeScreen(
                    apps = apps,
                    icon = { icons.get(it.packageName) },
                    onLaunch = ::launch,
                    onAppInfo = ::openAppInfo,
                    onUninstall = ::uninstall,
                    onOpenSettings = { startActivity(Intent(Settings.ACTION_SETTINGS)) },
                )
            }
        }
    }

    private fun launch(app: AppEntry) {
        val launcherApps = getSystemService(LauncherApps::class.java)
        launcherApps.startMainActivity(ComponentName(app.packageName, app.activityName), Process.myUserHandle(), null, null)
    }

    private fun openAppInfo(app: AppEntry) =
        startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", app.packageName, null)))

    @Suppress("DEPRECATION")
    private fun uninstall(app: AppEntry) =
        startActivity(Intent(Intent.ACTION_DELETE, Uri.fromParts("package", app.packageName, null)))
}
