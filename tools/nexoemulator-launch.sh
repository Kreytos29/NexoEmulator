#!/usr/bin/env bash
# NexoEmulator: abre Waydroid en la pantalla de inicio de NexoEmulator (horizontal, pantalla completa).
# El mapeador de NexoHub se enciende solo al abrir un juego con mapa (DBL, Free Fire…) y se apaga al salir.
export PATH="$HOME/.local/bin:$PATH"
SERIAL=192.168.240.112:5555
export ANDROID_SERIAL=$SERIAL
NEXO=$HOME/Documentos/NexoEmulator
LOG=/tmp/nexoemulator.log

exec 9>"${XDG_RUNTIME_DIR:-/tmp}/nexoemulator.lock"
if ! flock -n 9; then
    notify-send "NexoEmulator" "Ya se está abriendo, espera unos segundos…" 2>/dev/null
    exit 0
fi
exec >"$LOG" 2>&1

# Waydroid es uno solo: cerrar el modo XtMapper (cage) si quedó abierto y empezar limpio.
cage=$(pgrep -x cage_xtmapper)
[ -n "$cage" ] && kill $cage
waydroid session stop >/dev/null 2>&1
sleep 1

waydroid show-full-ui 9>&- &
ui=$!

for _ in $(seq 1 90); do
    adb connect "$SERIAL" >/dev/null 2>&1
    [ "$(adb shell getprop sys.boot_completed </dev/null 2>/dev/null | tr -d '\r')" = 1 ] && break
    sleep 2
done
adb shell wm fixed-to-user-rotation enabled </dev/null
adb shell wm user-rotation lock 0 </dev/null
adb shell wm set-ignore-orientation-request false </dev/null
# Que Android no apague la pantalla ni Waydroid congele el contenedor por inactividad
# (se congelaba en pleno juego: «Error de conexión» y la ventana desaparecía).
waydroid prop set persist.waydroid.suspend false >/dev/null 2>&1
adb shell settings put system screen_off_timeout 2147483647 </dev/null
adb shell svc power stayon true </dev/null

for _ in $(seq 1 30); do
    addr=$(hyprctl clients -j 2>/dev/null | python3 -I -c 'import json,sys
for c in json.load(sys.stdin):
    if "waydroid" in (c["class"] + " " + c["initialClass"]).lower(): print(c["address"]); break')
    if [ -n "$addr" ]; then
        hyprctl dispatch "hl.dsp.focus({ window = \"address:$addr\" })" >/dev/null
        hyprctl dispatch 'hl.dsp.window.fullscreen({ mode = "fullscreen" })' >/dev/null
        break
    fi
    sleep 1
done
adb shell input keyevent KEYCODE_HOME </dev/null

# Mapeador por juego mientras la ventana de Waydroid siga abierta.
cd "$NEXO/pc" || exit 1
python3 -u -m nexoemulator.mapper_watch --serial "$SERIAL" </dev/null 9>&- &
watch=$!
wait "$ui"
kill "$watch" 2>/dev/null
wait "$watch" 2>/dev/null
