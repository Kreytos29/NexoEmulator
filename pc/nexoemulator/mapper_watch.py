"""
Enciende el mapeador de teclas de NexoHub cuando el juego al frente en Waydroid tiene un mapa, y lo
apaga al salir (pantalla de inicio, otra app o Waydroid cerrado).

Un mapa sirve para un juego si su YAML tiene ``package: <paquete>``. Se buscan primero los mapas del
usuario (``~/.config/nexohub/keymaps``) y luego los de fábrica de NexoHub (``keymap/presets``).

Uso:  python3 -m nexoemulator.mapper_watch [--serial 192.168.240.112:5555]
"""
from __future__ import annotations

import argparse
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

from nexoemulator.discord_presence import foreground_package, make_adb

NEXOHUB_DIR = Path(os.environ.get("NEXOHUB_DIR", Path.home() / "Descargas/scrcpy-autoconfig"))
MAP_DIRS = [Path.home() / ".config/nexohub/keymaps", NEXOHUB_DIR / "keymap/presets"]
POLL_SECONDS = 1.5
_PACKAGE = re.compile(r"^package:\s*['\"]?([\w.]+)", re.MULTILINE)


def map_for_package(package: str | None, directories: list[Path]) -> str | None:
    """Nombre del mapa para ``package`` (el primero que se encuentre en ``directories``)."""
    if not package:
        return None
    for directory in directories:
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.yaml")):
            try:
                match = _PACKAGE.search(path.read_text(encoding="utf-8"))
            except OSError:
                continue
            if match and match.group(1) == package:
                return path.stem
    return None


class MapperProcess:
    """El proceso ``python3 -m keymap`` de NexoHub para un mapa."""

    def __init__(self, serial: str):
        self.serial = serial
        self.name: str | None = None
        self.process: subprocess.Popen | None = None

    def switch(self, name: str | None) -> None:
        if self.process and self.process.poll() is not None:
            self.process, self.name = None, None  # se cerró solo: se vuelve a lanzar
        if name == self.name:
            return
        self.stop()
        if name:
            self.process = subprocess.Popen(
                [sys.executable, "-m", "keymap", "--map", name, "--serial", self.serial],
                cwd=NEXOHUB_DIR, stdin=subprocess.DEVNULL,
            )
            self.name = name
            print(f"Mapeador: mapa «{name}» encendido", flush=True)

    def stop(self) -> None:
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            print(f"Mapeador: mapa «{self.name}» apagado", flush=True)
        self.process, self.name = None, None


def run(serial: str) -> None:
    adb = make_adb(serial)
    mapper = MapperProcess(serial)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        while True:
            try:
                package = foreground_package(adb("shell", "dumpsys", "activity", "activities"))
                if package is None:
                    adb("connect")
            except (OSError, subprocess.SubprocessError):
                package = None
            mapper.switch(map_for_package(package, MAP_DIRS))
            time.sleep(POLL_SECONDS)
    finally:
        mapper.stop()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mapeador de NexoHub según el juego abierto en Waydroid.")
    parser.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "192.168.240.112:5555"))
    args = parser.parse_args(argv)
    try:
        run(args.serial)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
