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

booted=0
for _ in $(seq 1 90); do
    adb connect "$SERIAL" >/dev/null 2>&1
    if [ "$(adb shell getprop sys.boot_completed </dev/null 2>/dev/null | tr -d '\r')" = 1 ]; then booted=1; break; fi
    sleep 2
done
if [ "$booted" != 1 ]; then
    notify-send "NexoEmulator" "Android no arrancó. Si desactivaste Waydroid, actívalo con: sudo systemctl enable --now waydroid-container" 2>/dev/null
    waydroid session stop >/dev/null 2>&1
    kill "$ui" 2>/dev/null
    exit 1
fi
adb shell wm fixed-to-user-rotation enabled </dev/null
adb shell wm user-rotation lock 0 </dev/null
adb shell wm set-ignore-orientation-request false </dev/null
# Que Android no apague la pantalla ni Waydroid congele el contenedor por inactividad
# (se congelaba en pleno juego: «Error de conexión» y la ventana desaparecía).
waydroid prop set persist.waydroid.suspend false >/dev/null 2>&1
adb shell settings put system screen_off_timeout 2147483647 </dev/null
adb shell svc power stayon true </dev/null

waydroid_window() {   # dirección de la ventana de Waydroid en Hyprland (vacío si no hay)
    hyprctl clients -j 2>/dev/null | python3 -I -c 'import json,sys
for c in json.load(sys.stdin):
    if "waydroid" in (c["class"] + " " + c["initialClass"]).lower(): print(c["address"]); break'
}

for _ in $(seq 1 30); do
    addr=$(waydroid_window)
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
# Barra lateral (como BlueStacks): visible con el emulador en ventana, oculta en pantalla completa.
python3 -u -m nexoemulator.sidebar --serial "$SERIAL" </dev/null 9>&- &
sidebar=$!

# Cerrar la ventana = cerrar el emulador. Antes Android seguía por detrás y este lanzador se
# quedaba esperando: al volver a abrir NexoEmulator no pasaba nada («ya se está abriendo»).
cerrar() {
    kill "$watch" "$sidebar" 2>/dev/null
    wait "$watch" "$sidebar" 2>/dev/null
    waydroid session stop >/dev/null 2>&1
    kill "$ui" 2>/dev/null
    # La barra lateral pulsa F10/F7 con el teclado virtual de ydotool: si el emulador se cerró a
    # mitad de una pulsación, Hyprland creía esa tecla apretada y Super sola (lanzador) dejaba de
    # funcionar. Reiniciarlo suelta cualquier tecla que haya quedado pegada.
    systemctl --user try-restart ydotool >/dev/null 2>&1
}
trap cerrar EXIT
trap 'exit 0' INT TERM
missing=0
while kill -0 "$ui" 2>/dev/null; do
    if [ -n "$(waydroid_window)" ]; then missing=0; else missing=$((missing + 1)); fi
    if [ "$missing" -ge 3 ]; then
        echo "Ventana de Waydroid cerrada: se cierra NexoEmulator."
        break
    fi
    sleep 1
done
