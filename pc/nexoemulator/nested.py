"""
La ventana de NexoEmulator: un Hyprland anidado (corre como una ventana dentro del escritorio)
con Android (Waydroid) y la barra lateral acoplada dentro.

Por qué Hyprland y no Sway/cage: dentro de una ventana, wlroots informa 0 Hz y Waydroid se queda
en 60 FPS; el Hyprland anidado informa la frecuencia de su monitor (200 Hz) y además admite la
barra acoplada (layer-shell). Probado el 2026-12-05.
"""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
HYPR_DIR = RUNTIME / "hypr"
CONFIG_PATH = RUNTIME / "nexoemulator" / "hyprland.lua"


def nested_config(width: int, height: int, refresh: float, cursor_theme: str, cursor_size: int) -> str:
    """Configuración (Lua) del Hyprland de dentro: un monitor a la frecuencia del real, sin
    huecos, bordes ni animaciones, y el mismo cursor que el escritorio."""
    return f'''-- Generado por NexoEmulator (no editar: se reescribe al abrir el emulador).
hl.env("XCURSOR_THEME", "{cursor_theme}")
hl.env("XCURSOR_SIZE", "{cursor_size}")
hl.monitor({{ output = "", mode = "{width}x{height}@{round(refresh)}", position = "0x0", scale = 1 }})
hl.config({{
    general = {{ gaps_in = 0, gaps_out = 0, border_size = 0 }},
    decoration = {{ rounding = 0, shadow = {{ enabled = false }}, blur = {{ enabled = false }} }},
    animations = {{ enabled = false }},
    misc = {{ disable_hyprland_logo = true, disable_splash_rendering = true, disable_watchdog_warning = true,
             background_color = 0xff0a0a0b }},
    cursor = {{ no_hardware_cursors = true }},
}})
'''


def new_signature(before: set[str], after: set[str]) -> str | None:
    """La instancia de Hyprland que apareció entre las dos miradas a $XDG_RUNTIME_DIR/hypr."""
    fresh = sorted(after - before)
    return fresh[-1] if fresh else None


def _instances() -> set[str]:
    return {p.name for p in HYPR_DIR.iterdir()} if HYPR_DIR.is_dir() else set()


class NestedHyprland:
    """Arranca el Hyprland de dentro y permite mandarle órdenes."""

    def __init__(self, width: int, height: int, refresh: float):
        self.size = (width, height, refresh)
        self.process: subprocess.Popen | None = None
        self.signature: str | None = None

    def start(self, timeout: float = 20) -> bool:
        width, height, refresh = self.size
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(nested_config(
            width, height, refresh,
            os.environ.get("XCURSOR_THEME", "Adwaita"), int(os.environ.get("XCURSOR_SIZE", "24")),
        ))
        before = _instances()
        log = open(RUNTIME / "nexoemulator" / "hyprland.log", "w")
        self.process = subprocess.Popen(["Hyprland", "-c", str(CONFIG_PATH)], stdin=subprocess.DEVNULL,
                                        stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline and self.process.poll() is None:
            self.signature = new_signature(before, _instances())
            if self.signature and (HYPR_DIR / self.signature / ".socket.sock").exists():
                return True
            time.sleep(0.2)
        return False

    def env(self) -> dict[str, str]:
        return {**os.environ, "HYPRLAND_INSTANCE_SIGNATURE": self.signature or ""}

    def exec(self, command: str) -> None:
        """Lanza ``command`` DENTRO (con el WAYLAND_DISPLAY del Hyprland anidado)."""
        lua = 'hl.dsp.exec_cmd("' + command.replace("\\", "\\\\").replace('"', '\\"') + '")'
        subprocess.run(["hyprctl", "dispatch", lua], env=self.env(), capture_output=True, timeout=5)

    def alive(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def stop(self) -> None:
        if self.alive():
            subprocess.run(["hyprctl", "dispatch", "hl.dsp.exit()"], env=self.env(), capture_output=True, timeout=5)
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.terminate()
