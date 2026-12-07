"""
Preferencias de NexoEmulator (``~/.config/nexoemulator/settings.json``) y lectura de datos de
Android para el panel de configuración (densidad, volumen, frecuencia, traducción ARM).
"""
from __future__ import annotations

import json
import re
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

DEFAULT_PATH = Path.home() / ".config" / "nexoemulator" / "settings.json"

# Dónde va el contador de FPS (como MSI Afterburner).
FPS_POSITIONS = [
    ("top-left", "Arriba a la izquierda"), ("top-center", "Arriba al centro"), ("top-right", "Arriba a la derecha"),
    ("bottom-left", "Abajo a la izquierda"), ("bottom-center", "Abajo al centro"), ("bottom-right", "Abajo a la derecha"),
]


# Límite de FPS: el Hyprland de dentro va a esta frecuencia y Android no dibuja más rápido.
FPS_LIMITS = [(0, "Máximo (el del monitor)"), (144, "144"), (120, "120"), (90, "90"), (60, "60"), (30, "30")]

# Tamaños de la ventana (modo ventana), en 16:9.
WINDOW_SIZES = [("720p", (1280, 720)), ("900p", (1600, 900)), ("1080p", (1920, 1080))]


def effective_refresh(monitor_hz: float, limit: int) -> float:
    """Frecuencia del Hyprland de dentro: la del monitor o el límite elegido (nunca por encima)."""
    return min(monitor_hz, limit) if limit else monitor_hz


def window_size(preset: str, monitor_w: int, monitor_h: int) -> tuple[int, int]:
    """Tamaño del preset, reducido (en 16:9) si no cabe en el 95 % del monitor."""
    width, height = dict(WINDOW_SIZES)[preset]
    max_w, max_h = int(monitor_w * 0.95), round(monitor_h * 0.95)
    scale = min(1.0, max_w / width, max_h / height)
    return int(width * scale), round(height * scale)


def fps_anchors(position: str) -> set[str]:
    """Bordes a los que se ancla el contador (sin izquierda ni derecha queda centrado)."""
    vertical, horizontal = position.split("-")
    return {vertical} | ({horizontal} if horizontal in ("left", "right") else set())


@dataclass
class Settings:
    show_fps: bool = False  # contador de FPS sobre el juego (estilo MSI Afterburner)
    fps_position: str = "top-left"
    start_fullscreen: bool = True  # abrir el emulador en pantalla completa (si no, en ventana)
    fps_limit: int = 0  # 0 = sin límite
    path: Path = field(default=DEFAULT_PATH, repr=False, compare=False)

    @classmethod
    def load(cls, path: Path = DEFAULT_PATH) -> "Settings":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        position = data.get("fps_position")
        valid = {key for key, _label in FPS_POSITIONS}
        return cls(show_fps=bool(data.get("show_fps", False)),
                   fps_position=position if position in valid else "top-left",
                   start_fullscreen=bool(data.get("start_fullscreen", True)),
                   fps_limit=data.get("fps_limit") if data.get("fps_limit") in dict(FPS_LIMITS) else 0,
                   path=path)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {k: v for k, v in asdict(self).items() if k != "path"}
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")


# ------------------------------------------------------------ lecturas de Android
def parse_density(text: str) -> tuple[int, int] | None:
    """(densidad en uso, densidad de fábrica) de ``wm density``."""
    physical = re.search(r"Physical density:\s*(\d+)", text)
    override = re.search(r"Override density:\s*(\d+)", text)
    if not physical:
        return None
    return (int(override.group(1)) if override else int(physical.group(1)), int(physical.group(1)))


def parse_volume(text: str) -> tuple[int, int] | None:
    """(volumen, máximo) de ``cmd media_session volume --get``."""
    match = re.search(r"volume is (\d+) in range \[\d+\.\.(\d+)\]", text)
    return (int(match.group(1)), int(match.group(2))) if match else None


def parse_refresh(text: str) -> int | None:
    match = re.search(r"fps=([\d.]+)", text)
    return round(float(match.group(1))) if match else None


def arm_translation_name(native_bridge: str) -> str:
    bridge = native_bridge.strip()
    if "houdini" in bridge:
        return "libhoudini (Intel)"
    if "ndk" in bridge:
        return "libndk (Google)"
    return "ninguna"


class Android:
    """Órdenes de ADB para el panel (cortas; el panel las llama fuera del hilo de la interfaz)."""

    def __init__(self, serial: str):
        self.serial = serial

    def shell(self, *args: str) -> str:
        try:
            return subprocess.run(["adb", "-s", self.serial, "shell", *args], capture_output=True, text=True,
                                  timeout=5, stdin=subprocess.DEVNULL).stdout
        except subprocess.TimeoutExpired:
            return ""

    def density(self):
        return parse_density(self.shell("wm", "density"))

    def set_density(self, dpi: int | None) -> None:
        self.shell("wm", "density", str(dpi) if dpi else "reset")

    def volume(self):
        return parse_volume(self.shell("cmd", "media_session", "volume", "--stream", "3", "--get"))

    def set_volume(self, value: int) -> None:
        self.shell("cmd", "media_session", "volume", "--stream", "3", "--set", str(value))

    def refresh(self):
        return parse_refresh(self.shell("dumpsys", "display"))

    def info(self) -> dict[str, str]:
        prop = lambda name: self.shell("getprop", name).strip()  # noqa: E731
        return {
            "Android": prop("ro.build.version.release"),
            "Modelo": f'{prop("ro.product.manufacturer")} {prop("ro.product.model")}',
            "Traducción ARM": arm_translation_name(prop("ro.dalvik.vm.native.bridge")),
        }
