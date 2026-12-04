"""
Enciende el mapeador de teclas de NexoHub cuando el juego al frente en Waydroid tiene un mapa, y lo
apaga al salir (pantalla de inicio, otra app o Waydroid cerrado).

Un mapa sirve para un juego si su YAML tiene ``package: <paquete>``. Se buscan primero los mapas del
usuario (``~/.config/nexohub/keymaps``) y luego los de fábrica de NexoHub (``keymap/presets``).

Uso:  python3 -m nexoemulator.mapper_watch [--serial 192.168.240.112:5555]
"""
from __future__ import annotations

import argparse
import fcntl
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import yaml

from nexoemulator.discord_presence import APPS_URI, foreground_package, make_adb, parse_app_list

NEXOHUB_DIR = Path(os.environ.get("NEXOHUB_DIR", Path.home() / "Descargas/scrcpy-autoconfig"))
USER_MAP_DIR = Path.home() / ".config/nexohub/keymaps"
MAP_DIRS = [USER_MAP_DIR, NEXOHUB_DIR / "keymap/presets"]
POLL_SECONDS = 1.5
APPS_RETRY_SECONDS = 60  # una app desconocida no vuelve a consultar la lista antes de esto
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


def map_slug(package: str) -> str:
    """Nombre de archivo seguro y único para el mapa de un paquete."""
    return re.sub(r"[^A-Za-z0-9_]", "_", package)


def wanted_map(package: str | None, apps: dict[str, tuple[str, bool]], directories: list[Path],
               user_dir: Path) -> tuple[str | None, bool]:
    """(mapa a usar, si se acaba de crear). Un juego sin mapa recibe uno vacío para llenarlo con F10."""
    name = map_for_package(package, directories)
    if name or package not in apps:
        return name, False
    label, is_game = apps[package]
    if not is_game:
        return None, False
    name = map_slug(package)
    user_dir.mkdir(parents=True, exist_ok=True)
    data = {"title": label, "package": package, "editor_key": "KEY_F10", "suspend_key": "KEY_F8",
            "overlay_key": "KEY_F7", "start_state": "cursor", "controls": []}
    with open(user_dir / f"{name}.yaml", "w", encoding="utf-8") as fh:
        fh.write("# Mapa creado por NexoEmulator para un juego nuevo: pulsa F10 en el juego para poner tus controles.\n")
        yaml.safe_dump(data, fh, allow_unicode=True, sort_keys=False)
    return name, True


def mapper_command(name: str, serial: str) -> list[str]:
    """El mapeador de NexoHub para Waydroid: el clic izquierdo va como toque del propio mapeo
    (si fuera por Waydroid, Android cancelaría el joystick al hacer clic)."""
    return [sys.executable, "-m", "keymap", "--map", name, "--serial", serial, "--click-touch"]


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
            self.process = subprocess.Popen(mapper_command(name, self.serial), cwd=NEXOHUB_DIR, stdin=subprocess.DEVNULL)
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


def single_instance(lock_path: Path):
    """Archivo con candado si este es el único vigilante; None si ya hay otro (dos se pelearían)."""
    handle = open(lock_path, "w")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def run(serial: str) -> None:
    adb = make_adb(serial)
    mapper = MapperProcess(serial)
    apps: dict[str, tuple[str, bool]] = {}
    apps_checked: dict[str, float] = {}
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        while True:
            try:
                package = foreground_package(adb("shell", "dumpsys", "activity", "activities"))
                if package is None:
                    adb("connect")
                elif (package not in apps or not apps[package][1]) and time.time() >= apps_checked.get(package, 0):
                    # Juego recién instalado o marcado como «Juego» en Ajustes: se vuelve a pedir la lista al launcher.
                    apps = parse_app_list(adb("shell", "content", "query", "--uri", APPS_URI)) or apps
                    apps_checked[package] = time.time() + APPS_RETRY_SECONDS
            except (OSError, subprocess.SubprocessError):
                package = None
            name, created = wanted_map(package, apps, MAP_DIRS, USER_MAP_DIR)
            if created:
                label = apps[package][0]
                print(f"Mapeador: mapa nuevo «{name}» para {label}", flush=True)
                subprocess.run(["notify-send", "-a", "NexoEmulator", f"Nuevo juego: {label}",
                                "Pulsa F10 dentro del juego para poner tus controles."], check=False)
            mapper.switch(name)
            time.sleep(POLL_SECONDS)
    finally:
        mapper.stop()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mapeador de NexoHub según el juego abierto en Waydroid.")
    parser.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "192.168.240.112:5555"))
    args = parser.parse_args(argv)
    lock = single_instance(Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "nexoemulator-mapper-watch.lock")
    if lock is None:
        print("Mapeador: ya hay un vigilante en marcha.", flush=True)
        return 0
    try:
        run(args.serial)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
