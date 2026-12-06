#!/usr/bin/env bash
# Corre DENTRO del Sway anidado: primero Android, cuando su ventana aparece, la barra a su derecha.
LOG=/tmp/nexo-spike.log
echo "WAYLAND_DISPLAY dentro de Sway: $WAYLAND_DISPLAY" >>"$LOG"
waydroid show-full-ui >>"$LOG" 2>&1 &
for _ in $(seq 1 60); do
    swaymsg -t get_tree | grep -q '"app_id": "Waydroid"' && break
    sleep 1
done
cd "$HOME/Documentos/NexoEmulator/pc" && python3 -u -m nexoemulator.sidebar --embedded >>"$LOG" 2>&1 &
