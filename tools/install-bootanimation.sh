#!/usr/bin/env bash
# Instala la animación de arranque de NexoEmulator en Waydroid (pide contraseña una vez).
# No toca la imagen de Android: la pone en la carpeta de superposición de Waydroid
# (/var/lib/waydroid/overlay), que tapa el archivo original.
#   bash tools/install-bootanimation.sh           instalar
#   bash tools/install-bootanimation.sh --revert  volver a la animación original
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST=/var/lib/waydroid/overlay/system/product/media   # /product es /system/product en esta imagen
ZIP="$ROOT/assets/bootanimation.zip"

if ! grep -q '^mount_overlays = True' /var/lib/waydroid/waydroid.cfg; then
    echo "Error: Waydroid tiene desactivada la superposición (mount_overlays)." >&2
    exit 1
fi
if [ "${1:-}" = "--revert" ]; then
    sudo rm -f "$DEST/bootanimation.zip" "$DEST/bootanimation-dark.zip"
    echo "Animación original restaurada."
else
    [ -f "$ZIP" ] || python3 -I "$ROOT/tools/make-bootanimation.py"
    sudo install -D -m 644 "$ZIP" "$DEST/bootanimation.zip"
    sudo install -D -m 644 "$ZIP" "$DEST/bootanimation-dark.zip"
    echo "Animación de NexoEmulator instalada."
fi
echo "Se verá la próxima vez que abras NexoEmulator (cierra la ventana de Waydroid si está abierta)."
