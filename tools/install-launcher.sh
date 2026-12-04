#!/usr/bin/env bash
# Compila el launcher de NexoEmulator, lo instala en Waydroid y lo pone como pantalla de inicio.
# Para volver al launcher original: tools/revert-launcher.sh
set -euo pipefail
source "$(dirname "$0")/_adb.sh"
adb_ready
(cd "$ROOT/android-launcher" && ./gradlew -q assembleDebug)
adb install -r "$ROOT/android-launcher/app/build/outputs/apk/debug/app-debug.apk" </dev/null
adb shell cmd package set-home-activity "$LAUNCHER_COMPONENT" </dev/null
echo "Pantalla de inicio: $(current_home)"
