#!/usr/bin/env bash
# Volumen de NexoEmulator (Android dentro de Waydroid), independiente del volumen del PC.
#   nexoemulator-volume up | down | mute
# Muestra la barra de volumen de Android. Atajos: Ctrl+Alt+↑ / ↓ / M (hypr-user.lua).
SERIAL="${ANDROID_SERIAL:-192.168.240.112:5555}"
case "${1:-}" in
    up) adj=raise ;; down) adj=lower ;; mute) adj=toggle_mute ;;
    *) echo "Uso: $0 up|down|mute" >&2; exit 2 ;;
esac
waydroid status 2>/dev/null | grep -q 'Session:.*RUNNING' || exit 0   # Waydroid cerrado: nada que hacer
adb connect "$SERIAL" >/dev/null 2>&1
exec timeout 5 adb -s "$SERIAL" shell cmd media_session volume --show --stream 3 --adj "$adj" >/dev/null 2>&1
