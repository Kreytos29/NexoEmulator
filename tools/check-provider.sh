#!/usr/bin/env bash
# Instala el launcher y comprueba que la app del PC puede leer, por ADB, la lista de apps y sus íconos.
set -uo pipefail
source "$(dirname "$0")/_adb.sh"
adb_ready
"$(dirname "$0")/install-launcher.sh" >/dev/null || { echo "FALLO: no se pudo instalar el launcher"; exit 1; }
AUTH=content://com.nexoemulator.launcher.apps
fails=0
ok() { echo "OK    $1"; }
bad() { echo "FALLO $1"; fails=$((fails + 1)); }

list=$(adb shell content query --uri "$AUTH/apps" </dev/null)
if grep -q 'package=com.bandainamcoent.dblegends_ww' <<<"$list"; then
    grep 'package=com.bandainamcoent.dblegends_ww' <<<"$list" | grep -q 'is_game=1' \
        && ok "lista de apps (DBL marcado como juego)" || bad "DBL aparece pero no como juego"
elif grep -q 'package=com.android.settings' <<<"$list"; then
    ok "lista de apps (Ajustes; DBL no está instalado)"
else
    bad "la lista de apps no tiene lo esperado: $(head -c 300 <<<"$list")"
fi

icon=/tmp/nexo-icon.png
adb shell content read --uri "$AUTH/icon/com.android.settings" </dev/null >"$icon"
file "$icon" | grep -q 'PNG image data, 192 x 192' && ok "ícono PNG 192x192" || bad "ícono: $(file "$icon")"

aapt2=$(ls -d "${ANDROID_HOME:-$HOME/Android/Sdk}"/build-tools/*/aapt2 | sort -V | tail -1)
"$aapt2" dump xmltree "$ROOT/android-launcher/app/build/outputs/apk/debug/app-debug.apk" --file AndroidManifest.xml \
    | grep -A6 'AppsProvider' | grep -qE '(^|[^a-zA-Z])permission.*android.permission.DUMP' \
    && ok "proveedor protegido con android.permission.DUMP" || bad "el proveedor no exige android.permission.DUMP"

exit "$fails"
