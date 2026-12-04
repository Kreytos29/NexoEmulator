#!/usr/bin/env bash
# Vuelve a poner el launcher original de Waydroid (Launcher3). No desinstala nada.
set -euo pipefail
source "$(dirname "$0")/_adb.sh"
adb_ready
adb shell cmd package set-home-activity "$LAUNCHER3_COMPONENT" </dev/null
echo "Pantalla de inicio: $(current_home)"
