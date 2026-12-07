"""
Puente de portapapeles entre el escritorio y la ventana del emulador (Hyprland anidado).

El Hyprland de dentro tiene su propio portapapeles: sin esto, lo copiado en Android no se podía
pegar en el PC ni al revés. Con ``wl-paste --watch`` en cada lado, cada texto nuevo se copia al
otro lado (solo si es distinto, así no rebota en bucle). Waydroid además necesita
``python-pyclip`` para pasar el portapapeles de Android a su Hyprland.

Uso interno:  python3 -m nexoemulator.clipboard push WAYLAND_DESTINO   (lee el texto de stdin)
"""
from __future__ import annotations

import os
import subprocess
import sys


def should_copy(new: str, other: str) -> bool:
    return bool(new) and new != other


def wayland_socket(instances: list[dict], signature: str) -> str | None:
    """El socket Wayland (``wayland-N``) de una instancia de ``hyprctl -j instances``."""
    for instance in instances:
        if instance.get("instance") == signature:
            return instance.get("wl_socket")
    return None


def _paste(display: str) -> str:
    env = {**os.environ, "WAYLAND_DISPLAY": display}
    try:
        return subprocess.run(["wl-paste", "--no-newline", "--type", "text"], capture_output=True, text=True,
                              env=env, timeout=3).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def push(target_display: str) -> None:
    """Copia el texto que llega por stdin al portapapeles de ``target_display`` si es nuevo allí."""
    text = sys.stdin.read()
    if should_copy(text, _paste(target_display)):
        env = {**os.environ, "WAYLAND_DISPLAY": target_display}
        subprocess.run(["wl-copy", "--type", "text/plain"], input=text, text=True, env=env, timeout=3)


class ClipboardBridge:
    """Dos vigilantes ``wl-paste --watch``: escritorio → emulador y emulador → escritorio."""

    def __init__(self, host_display: str, nested_display: str, cwd: str):
        self.pair = (host_display, nested_display)
        self.cwd = cwd
        self.processes: list[subprocess.Popen] = []

    def start(self) -> None:
        host, nested = self.pair
        for source, target in ((host, nested), (nested, host)):
            env = {**os.environ, "WAYLAND_DISPLAY": source}
            self.processes.append(subprocess.Popen(
                ["wl-paste", "--type", "text", "--watch", sys.executable, "-m", "nexoemulator.clipboard", "push", target],
                cwd=self.cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))

    def stop(self) -> None:
        for process in self.processes:
            if process.poll() is None:
                process.terminate()
        self.processes.clear()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "push":
        push(sys.argv[2])
