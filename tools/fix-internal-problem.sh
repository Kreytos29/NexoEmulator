#!/usr/bin/env bash
# Quita de raíz el aviso «Existe un problema interno con el dispositivo» (pide contraseña).
# Causa: la comprobación VINTF de Android falla en Waydroid por dos requisitos de sus matrices:
#   - compatibility_matrix.3.xml: exige el HAL de DRM 1.1 (HIDL); Waydroid trae el nuevo (AIDL).
#   - compatibility_matrix.device.xml: exige SELinux del kernel >= 30; en Waydroid está desactivado (0).
#   - compatibility_matrix.3..7.xml: exigen kernels 4.x/5.x con sus opciones; el PC usa el suyo (7.x).
# Se ponen copias corregidas en la carpeta de superposición de Waydroid (no toca la imagen original).
#   bash tools/fix-internal-problem.sh            aplicar
#   bash tools/fix-internal-problem.sh --revert   volver a la matriz original
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST_DIR=/var/lib/waydroid/overlay/system/etc/vintf
FILES=(compatibility_matrix.{3,4,5,6,7}.xml compatibility_matrix.device.xml)
if [ "${1:-}" = "--revert" ]; then
    for f in "${FILES[@]}"; do sudo rm -f "$DEST_DIR/$f"; done
    echo "Matriz original restaurada."
else
    for f in "${FILES[@]}"; do sudo install -D -m 644 "$ROOT/tools/vintf/$f" "$DEST_DIR/$f"; done
    echo "Listo: el aviso no debería volver a salir."
fi
echo "Se aplica la próxima vez que abras NexoEmulator (cierra la ventana si está abierta)."
