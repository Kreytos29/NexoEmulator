# NexoEmulator

Experiencia tipo BlueStacks para Linux sobre [Waydroid](https://waydro.id): asistente de
instalación, biblioteca de juegos y mapeador de teclado/ratón nativo. Licencia GPL-3.

Estado: en desarrollo (fase 1: launcher de Android). Lo que falta está en `docs/PENDIENTES.md`.

## Launcher de Android (`android-launcher/`)

Requiere Waydroid abierto y ADB conectado (`ANDROID_SERIAL`, por defecto `192.168.240.112:5555`).

- `tools/install-launcher.sh` — compila, instala y lo pone como pantalla de inicio.
- `tools/revert-launcher.sh` — vuelve al launcher original de Waydroid (Launcher3).
