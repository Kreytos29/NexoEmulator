#!/usr/bin/env bash
# Quita de raíz el aviso «Existe un problema interno con el dispositivo» (pide contraseña).
# Causa: la matriz de compatibilidad VINTF de Android exige el HAL de DRM 1.1 (HIDL) y el vendor
# de Waydroid trae el nuevo (AIDL, clearkey). Se marca ese requisito como opcional con una copia
# de la matriz en la carpeta de superposición de Waydroid (no toca la imagen original).
#   bash tools/fix-internal-problem.sh            aplicar
#   bash tools/fix-internal-problem.sh --revert   volver a la matriz original
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST=/var/lib/waydroid/overlay/system/etc/vintf/compatibility_matrix.3.xml
if [ "${1:-}" = "--revert" ]; then
    sudo rm -f "$DEST"
    echo "Matriz original restaurada."
else
    sudo install -D -m 644 "$ROOT/tools/vintf/compatibility_matrix.3.xml" "$DEST"
    echo "Listo: el aviso no debería volver a salir."
fi
echo "Se aplica la próxima vez que abras NexoEmulator (cierra la ventana si está abierta)."
