package com.nexoemulator.launcher

import android.content.ComponentName
import android.content.Intent
import android.content.pm.LauncherApps
import android.net.Uri
import android.os.Bundle
import android.os.Process
import android.provider.OpenableColumns
import android.provider.Settings
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.viewModels
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.ComposeView
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.nexoemulator.launcher.apps.AppEntry
import com.nexoemulator.launcher.apps.AppFilter
import com.nexoemulator.launcher.apps.AppsViewModel
import com.nexoemulator.launcher.apps.HomePrefsStore
import com.nexoemulator.launcher.install.ApkInstaller
import com.nexoemulator.launcher.install.InstallResult
import com.nexoemulator.launcher.install.OpenApkContract
import kotlin.concurrent.thread
import com.nexoemulator.launcher.ui.AppIcons
import com.nexoemulator.launcher.ui.HomeScreen
import com.nexoemulator.launcher.ui.KeyGuardLayout
import com.nexoemulator.launcher.ui.NexoTheme
import com.nexoemulator.launcher.ui.SettingsScreen
import com.nexoemulator.launcher.ui.ThemeChoice
import com.nexoemulator.launcher.ui.ThemeWallpaper

/** Pantalla de inicio (HOME) de Waydroid. */
class HomeActivity : ComponentActivity() {
    private val viewModel: AppsViewModel by viewModels()
    private val prefs by lazy { getSharedPreferences("nexo", MODE_PRIVATE) }
    private val homePrefs by lazy { HomePrefsStore(this) }
    private var showSettings by mutableStateOf(false)
    private val pickApk = registerForActivityResult(OpenApkContract()) { uri -> uri?.let(::installApk) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Atrás cierra Ajustes; en la pantalla de inicio no hace nada (no se cierra el launcher).
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                showSettings = false
            }
        })
        val iconSizePx = (72 * resources.displayMetrics.density).toInt()
        val root = KeyGuardLayout(this)
        root.addView(ComposeView(this).apply { setContent {
            val apps by viewModel.apps.collectAsStateWithLifecycle()
            val home by homePrefs.state.collectAsStateWithLifecycle()
            val icons = remember { AppIcons(packageManager, iconSizePx) }
            var theme by remember { mutableStateOf(ThemeChoice.fromKey(prefs.getString(KEY_THEME, null))) }
            val changeTheme = { choice: ThemeChoice ->
                theme = choice
                prefs.edit().putString(KEY_THEME, choice.key).apply()
                syncWallpaper(choice)
            }
            NexoTheme(theme) {
                if (showSettings) {
                    SettingsScreen(
                        apps = AppFilter.all(apps, home),
                        hidden = home.hidden,
                        icon = { icons.get(it.packageName) },
                        theme = theme,
                        onThemeChange = changeTheme,
                        onVisibleChange = { app, visible -> homePrefs.setVisible(app.packageName, visible) },
                        onGameChange = { app, game ->
                            val original = apps.firstOrNull { it.packageName == app.packageName }?.isGame ?: false
                            homePrefs.setGame(app, original, game)
                        },
                        onAndroidSettings = { startActivity(Intent(Settings.ACTION_SETTINGS)) },
                        onClose = { showSettings = false },
                    )
                } else {
                    HomeScreen(
                        apps = AppFilter.visible(apps, home),
                        icon = { icons.get(it.packageName) },
                        onLaunch = ::launch,
                        onAppInfo = ::openAppInfo,
                        onUninstall = ::uninstall,
                        onOpenSettings = { showSettings = true },
                        theme = theme,
                        onThemeChange = changeTheme,
                        onInstallApk = ::chooseApk,
                    )
                }
            }
        } })
        setContentView(root)
        root.requestFocus()
        syncWallpaper(ThemeChoice.fromKey(prefs.getString(KEY_THEME, null)))
    }

    /** Fondo de pantalla de Android con el tema (solo si cambió). */
    private fun syncWallpaper(theme: ThemeChoice) {
        if (!ThemeWallpaper.needsUpdate(prefs.getString(KEY_WALLPAPER, null), theme)) return
        thread(name = "nexo-wallpaper") {
            runCatching { ThemeWallpaper.apply(applicationContext, theme) }
                .onSuccess { prefs.edit().putString(KEY_WALLPAPER, ThemeWallpaper.stamp(theme)).apply() }
        }
    }

    /** Al volver al inicio con la tecla Inicio, se cierra Ajustes. */
    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        showSettings = false
    }

    /** «Instalar APK»: el explorador de Android, empezando en las Descargas del PC. */
    private fun chooseApk() {
        if (!packageManager.canRequestPackageInstalls()) {
            // Android pide permitir instalar apps desde NexoEmulator (una sola vez).
            startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:$packageName")))
            Toast.makeText(this, "Activa «Permitir de esta fuente», vuelve y toca Instalar APK otra vez.", Toast.LENGTH_LONG).show()
            return
        }
        pickApk.launch(arrayOf("*/*"))
    }

    private fun installApk(uri: Uri) {
        val name = displayName(uri) ?: uri.lastPathSegment ?: "app"
        Toast.makeText(this, "Instalando $name…", Toast.LENGTH_SHORT).show()
        thread(name = "nexo-install") {
            val result = ApkInstaller(applicationContext).installBlocking(name) {
                contentResolver.openInputStream(uri) ?: throw java.io.FileNotFoundException(name)
            }
            runOnUiThread {
                val text = when (result) {
                    is InstallResult.Success -> "Instalado ✓ $name"
                    is InstallResult.Failure -> result.message
                }
                Toast.makeText(this, text, Toast.LENGTH_LONG).show()
            }
        }
    }

    private fun displayName(uri: Uri): String? =
        contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { c ->
            if (c.moveToFirst()) c.getString(0) else null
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

    companion object {
        private const val KEY_THEME = "theme"
        private const val KEY_WALLPAPER = "wallpaper_theme"
    }
}
