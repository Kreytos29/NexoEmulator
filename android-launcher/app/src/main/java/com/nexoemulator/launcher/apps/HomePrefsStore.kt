package com.nexoemulator.launcher.apps

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

/** Guarda las preferencias de la pantalla de inicio (SharedPreferences «nexo»). */
class HomePrefsStore(context: Context) {
    private val prefs = context.getSharedPreferences("nexo", Context.MODE_PRIVATE)
    private val _state = MutableStateFlow(read())
    val state: StateFlow<HomePrefs> = _state

    fun setVisible(packageName: String, visible: Boolean) =
        update { it.copy(hidden = if (visible) it.hidden - packageName else it.hidden + packageName) }

    fun setGame(app: AppEntry, originallyGame: Boolean, game: Boolean) = update {
        val pkg = app.packageName
        when {
            game == originallyGame -> it.copy(markedGames = it.markedGames - pkg, unmarkedGames = it.unmarkedGames - pkg)
            game -> it.copy(markedGames = it.markedGames + pkg, unmarkedGames = it.unmarkedGames - pkg)
            else -> it.copy(unmarkedGames = it.unmarkedGames + pkg, markedGames = it.markedGames - pkg)
        }
    }

    private fun update(change: (HomePrefs) -> HomePrefs) {
        val next = change(_state.value)
        prefs.edit()
            .putStringSet(KEY_HIDDEN, next.hidden)
            .putStringSet(KEY_MARKED, next.markedGames)
            .putStringSet(KEY_UNMARKED, next.unmarkedGames)
            .apply()
        _state.value = next
    }

    private fun read() = HomePrefs(
        hidden = prefs.getStringSet(KEY_HIDDEN, emptySet())!!.toSet(),
        markedGames = prefs.getStringSet(KEY_MARKED, emptySet())!!.toSet(),
        unmarkedGames = prefs.getStringSet(KEY_UNMARKED, emptySet())!!.toSet(),
    )

    private companion object {
        const val KEY_HIDDEN = "hidden_apps"
        const val KEY_MARKED = "marked_games"
        const val KEY_UNMARKED = "unmarked_games"
    }
}
