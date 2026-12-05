#!/usr/bin/env bash
# Desactiva apps y servicios de Android que no sirven en un emulador para jugar (ahorra memoria y
# avisos). Solo DESACTIVA (pm disable-user): todo se puede volver a activar.
#   bash tools/debloat.sh            desactivar
#   bash tools/debloat.sh --revert   volver a activar todo
# NO se tocan: Google Play Services / Play Store (inicio de sesión y compras de los juegos),
# navegador, archivos y galería (descargar/instalar APK), ajustes, teclado ni telefonía base.
set -uo pipefail
export ANDROID_SERIAL="${ANDROID_SERIAL:-192.168.240.112:5555}"
PACKAGES=(
    com.google.android.syncadapters.calendar   # sincronizar calendario de Google
    com.google.android.apps.restore            # restaurar copias de Google (configuración inicial)
    com.google.android.tts                     # voz de lectura (texto a voz)
    com.google.android.ims                     # llamadas por internet / VoLTE
    com.stevesoltys.seedvault                  # copias de seguridad
    org.calyxos.backup.contacts                # copia de contactos
    com.google.android.setupwizard             # asistente de primer uso (ya hecho)
    com.google.android.partnersetup            # configuración de fabricante
    org.lineageos.waydroidupdater              # avisos de actualización de LineageOS/Waydroid
    com.google.android.configupdater           # actualizador de configuración de Google
    com.google.android.projection.gearhead     # Android Auto
    com.android.printspooler                   # impresión
    com.google.android.printservice.recommendation
    com.android.dreams.basic                   # protectores de pantalla
    com.android.dreams.phototable
    com.android.egg                            # huevo de pascua
    com.android.emergency                      # información de emergencia
    com.google.android.feedback                # enviar comentarios a Google
)
action=disable-user; verb="Desactivada"
[ "${1:-}" = "--revert" ] && { action=enable; verb="Activada"; }
adb connect "$ANDROID_SERIAL" >/dev/null 2>&1
for pkg in "${PACKAGES[@]}"; do
    if adb shell pm path "$pkg" </dev/null 2>/dev/null | grep -q package:; then
        out=$(adb shell pm "$action" --user 0 "$pkg" </dev/null 2>&1 | tr -d '\r')
        case "$out" in *"new state"*) echo "$verb: $pkg" ;; *) echo "No se pudo con $pkg: $out" ;; esac
    fi
done
