"""
Lanzador de NexoEmulator: abre la ventana integrada (Hyprland anidado) con Android y la barra
lateral dentro, y la cierra limpia (Android, mapeador, teclado virtual) al cerrar la ventana.

Uso:  python3 -m nexoemulator.launch   (lo llama ~/.local/bin/nexoemulator)
"""
from __future__ import annotations

import json
import re
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from nexoemulator.clipboard import ClipboardBridge, wayland_socket
from nexoemulator.mapper_watch import single_instance
from nexoemulator.nested import RUNTIME, NestedHyprland
from nexoemulator.settings import Settings, effective_refresh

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


class IdleInhibit:
    """Que el escritorio no se bloquee mientras se juega: el mapeador se queda con el teclado y el
    ratón, así que Hyprland/Caelestia no ven actividad y creían que el PC estaba sin usar.
    Usa el inhibidor de Caelestia (el de la taza de café) y lo deja como estaba al salir."""

    def __init__(self, run=None):
        self.run = run or self._caelestia
        self.enabled_by_us = False

    @staticmethod
    def _caelestia(*args: str) -> str:
        try:
            return subprocess.run(["qs", "-c", "caelestia", "ipc", "call", *args], capture_output=True,
                                  text=True, timeout=5).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            return ""

    def start(self) -> None:
        if self.run("idleInhibitor", "isEnabled") != "true":
            self.run("idleInhibitor", "enable")
            self.enabled_by_us = True

    def stop(self) -> None:
        if self.enabled_by_us:
            self.run("idleInhibitor", "disable")
            self.enabled_by_us = False


def container_ready() -> bool:
    """El servicio de Waydroid tiene que estar activo (o poder arrancar) para abrir Android."""
    state = subprocess.run(["systemctl", "is-active", "waydroid-container"], capture_output=True, text=True).stdout
    if state.strip() == "active":
        return True
    enabled = subprocess.run(["systemctl", "is-enabled", "waydroid-container"], capture_output=True, text=True).stdout
    return enabled.strip() == "enabled"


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


_INTERNAL_PROBLEM = ("problema interno", "internal problem")
_BOUNDS = re.compile(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"')


def internal_problem_button(ui_xml: str) -> tuple[int, int] | None:
    """Centro del botón «Aceptar» del aviso «Existe un problema interno con el dispositivo».

    Android lo muestra al arrancar porque los HAL de Waydroid no coinciden con su matriz de
    compatibilidad (VINTF): es inofensivo y no se puede evitar sin marcar Android como «eng»."""
    if not any(text in ui_xml for text in _INTERNAL_PROBLEM):
        return None
    for node in re.findall(r"<node [^>]*>", ui_xml):
        if 'resource-id="android:id/button1"' in node:
            match = _BOUNDS.search(node)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                return ((x1 + x2) // 2, (y1 + y2) // 2)
    return None


def dismiss_internal_problem(seconds: float = 12) -> None:
    """Cierra solo ese aviso si aparece en los primeros segundos tras arrancar."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        adb("shell", "uiautomator", "dump", "/sdcard/nexo-ui.xml")
        button = internal_problem_button(adb("shell", "cat", "/sdcard/nexo-ui.xml"))
        if button:
            adb("shell", "input", "tap", str(button[0]), str(button[1]))
            log("Aviso de «problema interno» cerrado.")
            return
        time.sleep(1)


class WindowWatch:
    """Cerrar la ventana = cerrar el emulador. El Hyprland de dentro NO termina al cerrarse su
    ventana (sigue funcionando sin ella), así que se vigila la ventana: si ya apareció y falta
    ``missing_needed`` veces seguidas, se da por cerrada."""

    def __init__(self, missing_needed: int = 3):
        self.missing_needed = missing_needed
        self.seen = False
        self.missing = 0

    def closed(self, present: bool) -> bool:
        if present:
            self.seen, self.missing = True, 0
            return False
        if not self.seen:
            return False
        self.missing += 1
        return self.missing >= self.missing_needed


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

    if not container_ready():
        notify("El servicio de Waydroid está apagado. Actívalo una vez con: "
               "sudo systemctl enable --now waydroid-container")
        return 1
    # Waydroid es uno solo: empezar limpio.
    subprocess.run(["pkill", "-x", "cage_xtmapper"], capture_output=True)
    subprocess.run(["waydroid", "session", "stop"], capture_output=True)

    monitor = next((m for m in host("monitors") or [] if m.get("focused")), None) or {}
    refresh = effective_refresh(float(monitor.get("refreshRate", 60)), Settings.load().fps_limit)
    nested = NestedHyprland(int(monitor.get("width", 1920)), int(monitor.get("height", 1080)), refresh)
    helpers: list[subprocess.Popen] = []
    idle = IdleInhibit()
    clipboard: ClipboardBridge | None = None

    def cleanup(*_args) -> None:
        log("Cerrando NexoEmulator…")
        for process in helpers:
            if process.poll() is None:
                process.terminate()
        subprocess.run(["waydroid", "session", "stop"], capture_output=True)
        nested.stop()
        idle.stop()
        if clipboard:
            clipboard.stop()
        # La barra pulsa F10/F7 con ydotool: si quedó una tecla pegada, Super dejaba de funcionar.
        subprocess.run(["systemctl", "--user", "try-restart", "ydotool"], capture_output=True)
        sys.exit(0)

    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)

    if not nested.start():
        notify("No se pudo abrir la ventana del emulador (Hyprland anidado).")
        return 1
    log(f"Hyprland anidado: {nested.signature}")
    idle.start()
    # Copiar y pegar entre el escritorio y el emulador (cada Hyprland tiene su portapapeles).
    nested_display = wayland_socket(host("instances") or [], nested.signature)
    if nested_display and os.environ.get("WAYLAND_DISPLAY"):
        clipboard = ClipboardBridge(os.environ["WAYLAND_DISPLAY"], nested_display, str(PC_DIR))
        clipboard.start()
    host_sig = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")
    nested.exec("waydroid show-full-ui")
    nested.exec(f"bash -c 'cd {PC_DIR} && NEXO_HOST_HYPRLAND={host_sig} NEXO_OUTER_PID={nested.process.pid} "
                f"exec python3 -u -m nexoemulator.sidebar --embedded >>{log_dir}/sidebar.log 2>&1'")

    # En cuanto aparezca la ventana: al frente y, si así lo eligió el usuario (⚙ → Pantalla),
    # a pantalla completa.
    start_fullscreen = Settings.load().start_fullscreen
    for _ in range(50):
        window = outer_window(nested.process.pid)
        if window:
            host_dispatch(f'hl.dsp.focus({{ window = "address:{window["address"]}" }})')
            if start_fullscreen:
                host_dispatch(f'hl.dsp.window.fullscreen({{ mode = "fullscreen", window = "address:{window["address"]}" }})')
            break
        time.sleep(0.2)

    if not wait_for_android():
        notify("Android no arrancó. Si desactivaste Waydroid: sudo systemctl enable --now waydroid-container")
        cleanup()
    prepare_android()
    dismiss_internal_problem()
    helpers.append(subprocess.Popen([sys.executable, "-u", "-m", "nexoemulator.mapper_watch", "--serial", SERIAL],
                                    cwd=PC_DIR, stdin=subprocess.DEVNULL))
    log("Listo.")

    # Cerrar la ventana cierra todo (el Hyprland de dentro seguiría vivo sin ella).
    watch = WindowWatch()
    while nested.alive():
        if watch.closed(present=outer_window(nested.process.pid) is not None):
            log("Ventana cerrada.")
            break
        time.sleep(1)
    cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
