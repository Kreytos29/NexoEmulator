#!/usr/bin/env bash
# Instala APK / XAPK / APKS / APKM en NexoEmulator (doble clic en el archivo o «Abrir con»).
cd "$(dirname "$(readlink -f "$0")")/../pc" || exit 1
exec python3 -m nexoemulator.install_apk "$@"
