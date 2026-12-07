#!/usr/bin/env bash
# Comparte ~/Descargas con Android (Waydroid) como la carpeta «Descargas del PC», para elegir
# APK desde el botón «Instalar APK» del launcher. Pide contraseña una vez; queda permanente.
#   bash tools/share-downloads.sh            compartir
#   bash tools/share-downloads.sh --revert   dejar de compartir
set -euo pipefail
SRC="$(xdg-user-dir DOWNLOAD 2>/dev/null || echo "$HOME/Descargas")"
DEST="$HOME/.local/share/waydroid/data/media/0/Descargas del PC"   # = /sdcard/Descargas del PC
UNIT="$(systemd-escape -p --suffix=mount "$DEST")"

if [ "${1:-}" = "--revert" ]; then
    sudo systemctl disable --now "$UNIT" 2>/dev/null || true
    sudo rm -f "/etc/systemd/system/$UNIT"
    sudo systemctl daemon-reload
    sudo rmdir "$DEST" 2>/dev/null || true
    echo "Ya no se comparte $SRC con Android."
    exit 0
fi

sudo mkdir -p "$DEST"
# OJO: si ya está compartida, $DEST ES ~/Descargas: cambiarle el dueño le quitaba la carpeta al
# usuario (pasó el 2026-12-07). Solo se toca el punto de montaje vacío, antes de montar.
if ! mountpoint -q "$DEST"; then
    sudo chown 1023:1023 "$DEST"   # media_rw, como las demás carpetas del almacenamiento de Android
fi
sudo tee "/etc/systemd/system/$UNIT" >/dev/null <<UNITEOF
[Unit]
Description=NexoEmulator: ${SRC} visible en Android como «Descargas del PC»

[Mount]
What=${SRC}
Where=${DEST}
Type=none
Options=bind

[Install]
WantedBy=multi-user.target
UNITEOF
sudo systemctl daemon-reload
sudo systemctl enable --now "$UNIT"
echo "Listo: $SRC aparece en Android como «Descargas del PC»."
