package com.nexoemulator.launcher.apps

/** Lo que el usuario eligió en Ajustes: qué apps ocultar y cuáles cuentan (o no) como juego. */
data class HomePrefs(
    val hidden: Set<String> = emptySet(),
    val markedGames: Set<String> = emptySet(),
    val unmarkedGames: Set<String> = emptySet(),
)

object AppFilter {
    /** Todas las apps con las marcas de juego del usuario aplicadas (para la lista de Ajustes). */
    fun all(apps: List<AppEntry>, prefs: HomePrefs): List<AppEntry> =
        AppSorting.sortForHome(
            apps.map { app ->
                when (app.packageName) {
                    in prefs.markedGames -> app.copy(isGame = true)
                    in prefs.unmarkedGames -> app.copy(isGame = false)
                    else -> app
                }
            },
        )

    /** Lo que se ve en la pantalla de inicio. */
    fun visible(apps: List<AppEntry>, prefs: HomePrefs): List<AppEntry> =
        all(apps, prefs).filterNot { it.packageName in prefs.hidden }
}
