package com.nexoemulator.launcher.install

import android.content.pm.PackageInstaller

/** Reglas puras: qué archivos se pueden instalar y qué partes de un paquete se instalan. */
object ApkFiles {
    enum class Kind { APK, BUNDLE }

    fun kind(fileName: String?): Kind? = when (fileName?.substringAfterLast('.', "")?.lowercase()) {
        "apk" -> Kind.APK
        "xapk", "apks", "apkm" -> Kind.BUNDLE // APKPure / APKMirror / bundletool: varios APK en un ZIP
        else -> null
    }

    /** Los APK partidos (base + configuraciones) de un paquete; no los «standalones» de bundletool. */
    fun isSplitEntry(entryName: String): Boolean =
        entryName.endsWith(".apk", ignoreCase = true) && !entryName.startsWith("standalones/")

    fun isObbEntry(entryName: String): Boolean = entryName.endsWith(".obb", ignoreCase = true)

    fun partName(entryName: String): String = entryName.substringAfterLast('/')

    private val REASONS = listOf(
        "NO_MATCHING_ABIS" to "No es compatible con el procesador (¿falta la traducción ARM?).",
        "OLDER_SDK" to "Necesita un Android más nuevo que el de Waydroid (Android 13).",
        "INSUFFICIENT_STORAGE" to "No hay espacio suficiente en Android.",
        "UPDATE_INCOMPATIBLE" to "Ya hay otra versión instalada con distinta firma: desinstálala primero.",
        "VERSION_DOWNGRADE" to "Es más vieja que la versión ya instalada.",
        "MISSING_SPLIT" to "Faltan partes del juego: descarga el paquete completo (.xapk/.apks).",
        "INVALID_APK" to "El archivo está dañado o incompleto (vuelve a descargarlo).",
        "PARSE_FAILED" to "El archivo está dañado o incompleto (vuelve a descargarlo).",
    )

    /** Motivo legible de un fallo del instalador de Android. */
    fun reason(status: Int, message: String?): String {
        if (status == PackageInstaller.STATUS_FAILURE_ABORTED) return "Instalación cancelada."
        val text = message.orEmpty()
        REASONS.firstOrNull { (code, _) -> code in text }?.let { return it.second }
        return if (text.isNotBlank()) "No se pudo instalar: $text" else "No se pudo instalar."
    }
}
