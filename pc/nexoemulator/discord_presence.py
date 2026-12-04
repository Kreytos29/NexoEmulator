"""
Presencia de Discord («Jugando a NexoEmulator — DB LEGENDS») según el juego abierto en Waydroid.

Cada pocos segundos pregunta por ADB qué app está al frente en Android. Si es un juego (según el
launcher de NexoEmulator), se lo dice a Discord por su socket local (Rich Presence); si se vuelve al
inicio o se cierra Waydroid, borra la presencia.

Uso:  python3 -m nexoemulator.discord_presence [--serial 192.168.240.112:5555]

El nombre que aparece tras «Jugando a» es el de la aplicación de Discord (DISCORD_APP_ID) y la
imagen es su ícono, ambos configurados en https://discord.com/developers/applications.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import socket
import struct
import subprocess
import sys
import time
import uuid

DISCORD_APP_ID = "1578503644163219498"  # aplicación «NexoEmulator» creada por Andrew
LAUNCHER_PACKAGE = "com.nexoemulator.launcher"
APPS_URI = "content://com.nexoemulator.launcher.apps/apps"
POLL_SECONDS = 5

OP_HANDSHAKE, OP_FRAME = 0, 1
_TOP = re.compile(r"topResumedActivity=ActivityRecord\{\S+ u\d+ ([\w.]+)/")
_ROW = re.compile(r"package=([\w.]+), activity=[^,]*, label=(.*), is_game=([01])\s*$")


# ----------------------------------------------------------------- protocolo
def encode_frame(op: int, payload: dict) -> bytes:
    data = json.dumps(payload).encode()
    return struct.pack("<II", op, len(data)) + data


def decode_frame(frame: bytes) -> tuple[int, dict]:
    op, length = struct.unpack("<II", frame[:8])
    return op, json.loads(frame[8:8 + length])


# ---------------------------------------------------------------- lo de Android
def foreground_package(dumpsys: str) -> str | None:
    match = _TOP.search(dumpsys)
    return match.group(1) if match else None


def parse_app_list(content_query: str) -> dict[str, tuple[str, bool]]:
    apps = {}
    for line in content_query.splitlines():
        match = _ROW.search(line)
        if match:
            apps[match.group(1)] = (match.group(2), match.group(3) == "1")
    return apps


def build_activity(package: str | None, apps: dict[str, tuple[str, bool]], started_at: int) -> dict | None:
    """La actividad de Discord para la app al frente, o None si no es un juego."""
    if package is None or package == LAUNCHER_PACKAGE:
        return None
    label, is_game = apps.get(package, (None, False))
    if not is_game:
        return None
    return {"details": label, "state": "en NexoEmulator", "timestamps": {"start": started_at}}


# ------------------------------------------------------------------- Discord
class DiscordIPC:
    def __init__(self, app_id: str):
        self.app_id = app_id
        self.sock: socket.socket | None = None

    def connect(self) -> bool:
        runtime = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
        for index in range(10):
            path = os.path.join(runtime, f"discord-ipc-{index}")
            try:
                sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                sock.settimeout(5)
                sock.connect(path)
                sock.sendall(encode_frame(OP_HANDSHAKE, {"v": 1, "client_id": self.app_id}))
                self._read(sock)
                self.sock = sock
                return True
            except OSError:
                continue
        return False

    def set_activity(self, activity: dict | None) -> None:
        if self.sock is None and not self.connect():
            raise OSError("Discord no está abierto")
        payload = {"cmd": "SET_ACTIVITY", "args": {"pid": os.getpid(), "activity": activity}, "nonce": str(uuid.uuid4())}
        try:
            self.sock.sendall(encode_frame(OP_FRAME, payload))
            self._read(self.sock)
        except OSError:
            self.close()
            raise

    def close(self) -> None:
        if self.sock:
            self.sock.close()
        self.sock = None

    @staticmethod
    def _read(sock: socket.socket) -> dict:
        header = sock.recv(8)
        if len(header) < 8:
            raise OSError("Discord cerró la conexión")
        _op, length = struct.unpack("<II", header)
        data = b""
        while len(data) < length:
            chunk = sock.recv(length - len(data))
            if not chunk:
                raise OSError("Discord cerró la conexión")
            data += chunk
        return json.loads(data)


# ----------------------------------------------------------------------- bucle
def _adb(serial: str, *args: str) -> str:
    result = subprocess.run(["adb", "-s", serial, "shell", *args], capture_output=True, text=True,
                            timeout=10, stdin=subprocess.DEVNULL)
    return result.stdout


def run(serial: str) -> None:
    discord = DiscordIPC(DISCORD_APP_ID)
    current: str | None = None  # paquete del juego que se está mostrando
    started_at = 0
    apps: dict[str, tuple[str, bool]] = {}
    while True:
        try:
            package = foreground_package(_adb(serial, "dumpsys", "activity", "activities"))
        except (OSError, subprocess.TimeoutExpired):
            package = None  # Waydroid cerrado
        if package and package not in apps:
            apps = parse_app_list(_adb(serial, "content", "query", "--uri", APPS_URI))
        activity_package = package if build_activity(package, apps, 0) else None
        if activity_package != current:
            started_at = int(time.time())
            try:
                discord.set_activity(build_activity(activity_package, apps, started_at))
                current = activity_package
                print(f"Discord: {apps[current][0] if current else 'sin juego'}", flush=True)
            except OSError as exc:
                print(f"Discord: {exc}; reintento en {POLL_SECONDS} s", file=sys.stderr, flush=True)
        time.sleep(POLL_SECONDS)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Presencia de Discord con el juego abierto en Waydroid.")
    parser.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "192.168.240.112:5555"))
    args = parser.parse_args(argv)
    try:
        run(args.serial)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
