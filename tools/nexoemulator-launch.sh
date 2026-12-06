#!/usr/bin/env bash
# NexoEmulator: ventana integrada (Hyprland anidado) con Android y la barra dentro.
# El lanzador anterior (Waydroid suelto + barra flotante) sigue en nexoemulator-clasico.
export PATH="$HOME/.local/bin:$PATH"
cd "$HOME/Documentos/NexoEmulator/pc" || exit 1
exec python3 -u -m nexoemulator.launch >"${XDG_RUNTIME_DIR:-/tmp}/nexoemulator.log" 2>&1
