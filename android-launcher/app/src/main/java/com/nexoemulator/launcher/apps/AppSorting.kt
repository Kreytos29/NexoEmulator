package com.nexoemulator.launcher.apps

import android.content.pm.ApplicationInfo
import java.text.Collator
import java.util.Locale

/** Reglas puras (sin Android en ejecución) para clasificar y ordenar las apps. */
object AppSorting {
    fun isGame(appCategory: Int, appFlags: Int): Boolean =
        appCategory == ApplicationInfo.CATEGORY_GAME || (appFlags and ApplicationInfo.FLAG_IS_GAME) != 0

    /** Juegos primero; dentro de cada grupo, alfabético sin distinguir mayúsculas ni tildes. */
    fun sortForHome(apps: List<AppEntry>): List<AppEntry> {
        val collator = Collator.getInstance(Locale("es")).apply { strength = Collator.PRIMARY }
        return apps.sortedWith(
            compareBy<AppEntry> { !it.isGame }.thenComparator { a, b -> collator.compare(a.label, b.label) },
        )
    }

    fun displayLabel(label: String?, packageName: String): String =
        label?.trim().takeUnless { it.isNullOrEmpty() } ?: packageName
}
