"""
Lógica pura de la barra lateral (sin GTK): cuándo se muestra y qué hace cada botón.
La interfaz está en ``sidebar.py``.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

# Teclas del mapeador de NexoHub (códigos evdev para ydotool).
KEY_F10, KEY_F7 = 68, 65


def is_emulator(client: dict) -> bool:
    return "waydroid" in (str(client.get("class", "")) + " " + str(client.get("initialClass", ""))).lower()


def emulator_window(clients: list[dict]) -> dict | None:
    for client in clients:
        if is_emulator(client) and client.get("mapped", True) and not client.get("hidden"):
            return client
    return None


def sidebar_target(clients: list[dict], monitors: list[dict]) -> str | None:
    """Monitor donde mostrar la barra, o None: solo junto a un emulador en ventana (no pantalla
    completa, como BlueStacks) y en el escritorio que se está viendo."""
    window = emulator_window(clients)
    if window is None or window.get("fullscreen"):
        return None
    workspace = (window.get("workspace") or {}).get("id")
    for monitor in monitors:
        if monitor.get("id") == window.get("monitor"):
            visible = {(monitor.get("activeWorkspace") or {}).get("id"), (monitor.get("specialWorkspace") or {}).get("id")}
            return monitor.get("name") if workspace in visible else None
    return None


def action_command(action: str, serial: str) -> list[str] | None:
    """Comando de un botón (None = lo resuelve la interfaz: pantalla completa, captura, cerrar)."""
    keyevents = {"back": "KEYCODE_BACK", "home": "KEYCODE_HOME", "recents": "KEYCODE_APP_SWITCH"}
    if action in keyevents:
        return ["adb", "-s", serial, "shell", "input", "keyevent", keyevents[action]]
    if action == "editor":
        return ["ydotool", "key", f"{KEY_F10}:1", f"{KEY_F10}:0"]
    if action == "keys":
        return ["ydotool", "key", f"{KEY_F7}:1", f"{KEY_F7}:0"]
    if action == "vol_up":
        return ["nexoemulator-volume", "up"]
    if action == "vol_down":
        return ["nexoemulator-volume", "down"]
    if action == "install":
        return ["nexoemulator-install"]
    return None


def screenshot_path(folder: Path, now: datetime) -> Path:
    return folder / f"NexoEmulator_{now:%Y-%m-%d_%H-%M-%S}.png"


def panel_geometry(window: dict, monitor: dict, width: int) -> tuple[int, int, int, str]:
    """(x, y, alto, lado) de la barra pegada a la ventana del emulador, en coordenadas globales.

    A la derecha de la ventana si cabe dentro del área útil del monitor (sin pisar lo reservado
    por Caelestia); si no, a la izquierda; si tampoco, dentro de la ventana en su borde derecho."""
    (wx, wy), (ww, wh) = window["at"], window["size"]
    left_res, _top, right_res, _bottom = (monitor.get("reserved") or [0, 0, 0, 0])[:4]
    left_limit = monitor["x"] + left_res
    right_limit = monitor["x"] + monitor["width"] - right_res
    if wx + ww + width <= right_limit:
        return (wx + ww, wy, wh, "right")
    if wx - width >= left_limit:
        return (wx - width, wy, wh, "left")
    return (wx + ww - width, wy, wh, "inside")
