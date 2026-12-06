#!/usr/bin/env bash
# Lanza la prueba: una ventana de Sway (anidado) en Hyprland con Waydroid + barra dentro.
: >/tmp/nexo-spike.log
waydroid session stop >/dev/null 2>&1
export WLR_WL_OUTPUTS=1
exec sway -c "$HOME/Documentos/NexoEmulator/spike/sway/config" >>/tmp/nexo-spike.log 2>&1
