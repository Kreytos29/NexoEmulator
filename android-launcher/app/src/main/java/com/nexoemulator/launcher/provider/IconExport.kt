package com.nexoemulator.launcher.provider

/** Reglas puras del proveedor de íconos (rutas `/icon/<paquete>`). */
object IconExport {
    private val PACKAGE = Regex("^[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z0-9_]+)+$")

    fun targetSizePx(): Int = 192

    /** Solo lectura: abrir en modo escritura saltaría el permiso de lectura (DUMP). */
    fun allowsMode(mode: String): Boolean = mode == "r"

    /** El paquete de una ruta `/icon/<paquete>`, o null si la ruta no es válida. */
    fun pathPackage(uriPath: String): String? {
        val name = uriPath.removePrefix("/icon/").takeIf { it != uriPath } ?: return null
        return name.takeIf { PACKAGE.matches(it) }
    }
}
