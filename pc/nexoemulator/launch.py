"""
Lanzador de NexoEmulator: abre la ventana integrada (Hyprland anidado) con Android y la barra
lateral dentro, y la cierra limpia (Android, mapeador, teclado virtual) al cerrar la ventana.

Uso:  python3 -m nexoemulator.launch   (lo llama ~/.local/bin/nexoemulator)
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from nexoemulator.mapper_watch import single_instance
from nexoemulator.nested import RUNTIME, NestedHyprland

SERIAL = os.environ.get("ANDROID_SERIAL", "192.168.240.112:5555")
PC_DIR = Path(__file__).resolve().parent.parent
BOOT_TIMEOUT = 180


def log(message: str) -> None:
    print(time.strftime("%H:%M:%S"), message, flush=True)


def notify(body: str) -> None:
    subprocess.run(["notify-send", "-a", "NexoEmulator", "-i", "nexoemulator", "NexoEmulator", body], check=False)


def host(*args: str):
    """``hyprctl -j`` del escritorio (el Hyprland de fuera)."""
    try:
        out = subprocess.run(["hyprctl", "-j", *args], capture_output=True, text=True, timeout=3).stdout
        return json.loads(out) if out else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None


def host_dispatch(lua: str) -> None:
    subprocess.run(["hyprctl", "dispatch", lua], capture_output=True, timeout=3)


def adb(*args: str, timeout: float = 10) -> str:
    try:
        return subprocess.run(["adb", "-s", SERIAL, *args], capture_output=True, text=True,
                              timeout=timeout, stdin=subprocess.DEVNULL).stdout
    except subprocess.TimeoutExpired:
        return ""


def wait_for_android() -> bool:
    deadline = time.monotonic() + BOOT_TIMEOUT
    while time.monotonic() < deadline:
        subprocess.run(["adb", "connect", SERIAL], capture_output=True, timeout=10, stdin=subprocess.DEVNULL)
        if adb("shell", "getprop", "sys.boot_completed").strip() == "1":
            return True
        time.sleep(2)
    return False


def prepare_android() -> None:
    """Horizontal forzado y sin congelarse por inactividad (ver waydroid-setup)."""
    adb("shell", "wm", "fixed-to-user-rotation", "enabled")
    adb("shell", "wm", "user-rotation", "lock", "0")
    adb("shell", "wm", "set-ignore-orientation-request", "false")
    subprocess.run(["waydroid", "prop", "set", "persist.waydroid.suspend", "false"], capture_output=True)
    adb("shell", "settings", "put", "system", "screen_off_timeout", "2147483647")
    adb("shell", "svc", "power", "stayon", "true")
    adb("shell", "input", "keyevent", "KEYCODE_HOME")


def outer_window(pid: int) -> dict | None:
    """La ventana del Hyprland anidado en el escritorio (por el pid del proceso)."""
    for client in host("clients") or []:
        if client.get("pid") == pid:
            return client
    return None


def main() -> int:
    lock = single_instance(RUNTIME / "nexoemulator.lock")
    if lock is None:
        notify("Ya está abierto (o abriéndose).")
        return 0
    log_dir = RUNTIME / "nexoemulator"
    log_dir.mkdir(parents=True, exist_ok=True)

    # Waydroid es uno solo: empezar limpio.
    subprocess.run(["pkill", "-x", "cage_xtmapper"], capture_output=True)
    subprocess.run(["waydroid", "session", "stop"], capture_output=True)

    monitor = next((m for m in host("monitors") or [] if m.get("focused")), None) or {}
    nested = NestedHyprland(int(monitor.get("width", 1920)), int(monitor.get("height", 1080)),
                            float(monitor.get("refreshRate", 60)))
    helpers: list[subprocess.Popen] = []

    def cleanup(*_args) -> None:
        log("Cerrando NexoEmulator…")
        for process in helpers:
            if process.poll() is None:
                process.terminate()
        subprocess.run(["waydroid", "session", "stop"], capture_output=True)
        nested.stop()
        # La barra pulsa F10/F7 con ydotool: si quedó una tecla pegada, Super dejaba de funcionar.
        subprocess.run(["systemctl", "--user", "try-restart", "ydotool"], capture_output=True)
        sys.exit(0)

    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)

    if not nested.start():
        notify("No se pudo abrir la ventana del emulador (Hyprland anidado).")
        return 1
    log(f"Hyprland anidado: {nested.signature}")
    host_sig = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")
    nested.exec("waydroid show-full-ui")
    nested.exec(f"bash -c 'cd {PC_DIR} && NEXO_HOST_HYPRLAND={host_sig} NEXO_OUTER_PID={nested.process.pid} "
                f"exec python3 -u -m nexoemulator.sidebar --embedded >>{log_dir}/sidebar.log 2>&1'")

    # La ventana a pantalla completa en cuanto aparezca.
    for _ in range(50):
        window = outer_window(nested.process.pid)
        if window:
            host_dispatch(f'hl.dsp.focus({{ window = "address:{window["address"]}" }})')
            host_dispatch(f'hl.dsp.window.fullscreen({{ mode = "fullscreen", window = "address:{window["address"]}" }})')
            break
        time.sleep(0.2)

    if not wait_for_android():
        notify("Android no arrancó. Si desactivaste Waydroid: sudo systemctl enable --now waydroid-container")
        cleanup()
    prepare_android()
    helpers.append(subprocess.Popen([sys.executable, "-u", "-m", "nexoemulator.mapper_watch", "--serial", SERIAL],
                                    cwd=PC_DIR, stdin=subprocess.DEVNULL))
    log("Listo.")

    # Cerrar la ventana termina el Hyprland anidado: entonces se cierra todo.
    while nested.alive():
        time.sleep(1)
    cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
