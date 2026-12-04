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
import androidx.compose.ui.platform.ComposeView
import androidx.activity.viewModels
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.nexoemulator.launcher.apps.AppEntry
import com.nexoemulator.launcher.apps.AppsViewModel
import com.nexoemulator.launcher.ui.AppIcons
import com.nexoemulator.launcher.ui.HomeScreen
import com.nexoemulator.launcher.ui.KeyGuardLayout
import com.nexoemulator.launcher.ui.NexoTheme
import com.nexoemulator.launcher.ui.ThemeChoice

/** Pantalla de inicio (HOME) de Waydroid. */
class HomeActivity : ComponentActivity() {
    private val viewModel: AppsViewModel by viewModels()
    private val prefs by lazy { getSharedPreferences("nexo", MODE_PRIVATE) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // En la pantalla de inicio, Atrás no hace nada (no se cierra el launcher).
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() = Unit
        })
        val iconSizePx = (72 * resources.displayMetrics.density).toInt()
        val root = KeyGuardLayout(this)
        root.addView(ComposeView(this).apply { setContent {
            val apps by viewModel.apps.collectAsStateWithLifecycle()
            val icons = remember { AppIcons(packageManager, iconSizePx) }
            var theme by remember { mutableStateOf(ThemeChoice.fromKey(prefs.getString(KEY_THEME, null))) }
            NexoTheme(theme) {
                HomeScreen(
                    apps = apps,
                    icon = { icons.get(it.packageName) },
                    onLaunch = ::launch,
                    onAppInfo = ::openAppInfo,
                    onUninstall = ::uninstall,
                    onOpenSettings = { startActivity(Intent(Settings.ACTION_SETTINGS)) },
                    theme = theme,
                    onThemeChange = { choice ->
                        theme = choice
                        prefs.edit().putString(KEY_THEME, choice.key).apply()
                    },
                )
            }
        } })
        setContentView(root)
        root.requestFocus()
    }

    private fun launch(app: AppEntry) {
        val launcherApps = getSystemService(LauncherApps::class.java)
        launcherApps.startMainActivity(ComponentName(app.packageName, app.activityName), Process.myUserHandle(), null, null)
    }

    private fun openAppInfo(app: AppEntry) =
        startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", app.packageName, null)))

    companion object {
        private const val KEY_THEME = "theme"
    }

    @Suppress("DEPRECATION")
    private fun uninstall(app: AppEntry) =
        startActivity(Intent(Intent.ACTION_DELETE, Uri.fromParts("package", app.packageName, null)))
}
