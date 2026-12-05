"""
Instala en Waydroid los APK descargados de internet, con doble clic.

Acepta .apk y los paquetes de varias partes .xapk (APKPure), .apks y .apkm (APKMirror): se
descomprimen en una carpeta temporal propia y se instalan juntos (``adb install-multiple``); los
datos OBB de los .xapk se copian a /sdcard/Android/obb/<paquete>/. Si Waydroid está cerrado se
arranca en segundo plano. Avisa con notificaciones del escritorio.

Uso:  python3 -m nexoemulator.install_apk ARCHIVO [ARCHIVO…]   (sin archivos: elegir uno)
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

SERIAL = os.environ.get("ANDROID_SERIAL", "192.168.240.112:5555")
BUNDLE_SUFFIXES = (".xapk", ".apks", ".apkm")
BOOT_TIMEOUT = 150

_REASONS = {
    "NO_MATCHING_ABIS": "No es compatible con el procesador (¿falta la traducción ARM?).",
    "OLDER_SDK": "Necesita un Android más nuevo que el de Waydroid (Android 13).",
    "INSUFFICIENT_STORAGE": "No hay espacio suficiente en Android.",
    "UPDATE_INCOMPATIBLE": "Ya hay otra versión instalada con distinta firma: desinstálala primero.",
    "VERSION_DOWNGRADE": "Es más vieja que la versión ya instalada.",
    "INVALID_APK": "El archivo está dañado o incompleto (vuelve a descargarlo).",
    "PARSE_FAILED": "El archivo está dañado o incompleto (vuelve a descargarlo).",
    "MISSING_SPLIT": "Faltan partes del juego: descarga el paquete completo (.xapk/.apks).",
}


# ------------------------------------------------------------- lógica pura
def classify(path: Path) -> str | None:
    suffix = path.suffix.lower()
    if suffix == ".apk":
        return "apk"
    if suffix in BUNDLE_SUFFIXES:
        return "bundle"
    return None


def bundle_contents(folder: Path) -> tuple[list[Path], list[tuple[str, Path]]]:
    """APK (base primero) y OBB (paquete, archivo) de un paquete ya descomprimido."""
    apks = sorted(folder.rglob("*.apk"), key=lambda p: (p.name != "base.apk", p.name))
    obbs = sorted((p.parent.name, p) for p in folder.rglob("*.obb"))
    return apks, obbs


def adb_commands(apks: list[Path], obbs: list[tuple[str, Path]]) -> list[list[str]]:
    commands: list[list[str]] = []
    for package in sorted({pkg for pkg, _ in obbs}):
        commands.append(["shell", "mkdir", "-p", f"/sdcard/Android/obb/{package}"])
    for package, obb in obbs:
        commands.append(["push", str(obb), f"/sdcard/Android/obb/{package}/{obb.name}"])
    files = [str(p) for p in apks]
    if len(files) == 1:
        commands.append(["install", "-r", "-g", files[0]])
    elif files:
        commands.append(["install-multiple", "-r", "-g", *files])
    return commands


def failure_reason(output: str) -> str:
    for code, reason in _REASONS.items():
        if code in output:
            return reason
    match = re.search(r"Failure \[([^\]]+)\]", output)
    return match.group(1) if match else (output.strip().splitlines() or ["Error desconocido"])[-1]


# --------------------------------------------------------------- acciones
def notify(title: str, body: str = "") -> None:
    subprocess.run(["notify-send", "-a", "NexoEmulator", "-i", "nexoemulator", title, body], check=False)


def adb(*args: str, timeout: float = 600) -> subprocess.CompletedProcess:
    return subprocess.run(["adb", "-s", SERIAL, *args], capture_output=True, text=True,
                          timeout=timeout, stdin=subprocess.DEVNULL)


def android_ready() -> bool:
    subprocess.run(["adb", "connect", SERIAL], capture_output=True, timeout=10, stdin=subprocess.DEVNULL)
    try:
        return adb("shell", "getprop", "sys.boot_completed", timeout=10).stdout.strip() == "1"
    except subprocess.TimeoutExpired:
        return False


def ensure_android() -> bool:
    """Waydroid listo para instalar (lo arranca sin ventana si estaba cerrado)."""
    if android_ready():
        return True
    notify("Iniciando Android…", "NexoEmulator estaba cerrado; esto tarda unos segundos.")
    subprocess.Popen(["waydroid", "session", "start"], stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    deadline = time.monotonic() + BOOT_TIMEOUT
    while time.monotonic() < deadline:
        if android_ready():
            return True
        time.sleep(3)
    return False


def install(path: Path) -> bool:
    kind = classify(path)
    if kind is None:
        notify("No se puede instalar", f"{path.name}: no es un .apk, .xapk, .apks ni .apkm.")
        return False
    notify("Instalando…", path.name)
    workdir = None
    try:
        if kind == "apk":
            apks, obbs = [path], []
        else:
            workdir = Path(tempfile.mkdtemp(prefix="nexo-apk-"))
            try:
                with zipfile.ZipFile(path) as bundle:
                    bundle.extractall(workdir)
            except (zipfile.BadZipFile, RuntimeError) as exc:
                notify("No se pudo instalar", f"{path.name}: el paquete está dañado o protegido ({exc}).")
                return False
            apks, obbs = bundle_contents(workdir)
            if not apks:
                notify("No se pudo instalar", f"{path.name}: el paquete no tiene ningún APK.")
                return False
        for command in adb_commands(apks, obbs):
            result = adb(*command)
            output = result.stdout + result.stderr
            if result.returncode != 0 or "Failure" in output or "failed" in output.lower():
                notify("No se pudo instalar", f"{path.name}: {failure_reason(output)}")
                return False
        notify("Instalado ✓", f"{path.stem} ya está en NexoEmulator.")
        return True
    except subprocess.TimeoutExpired:
        notify("No se pudo instalar", f"{path.name}: Android no respondió a tiempo.")
        return False
    finally:
        if workdir:
            shutil.rmtree(workdir, ignore_errors=True)


def choose_files() -> list[Path]:
    if not shutil.which("zenity"):
        return []
    result = subprocess.run(
        ["zenity", "--file-selection", "--multiple", "--separator=\n", "--title=Instalar en NexoEmulator",
         "--file-filter=Apps de Android | *.apk *.xapk *.apks *.apkm"],
        capture_output=True, text=True)
    return [Path(line) for line in result.stdout.splitlines() if line]


def main(argv: list[str] | None = None) -> int:
    files = [Path(a) for a in (sys.argv[1:] if argv is None else argv)] or choose_files()
    if not files:
        return 0
    if not ensure_android():
        notify("No se pudo instalar", "Android (Waydroid) no arrancó. Abre NexoEmulator y prueba otra vez.")
        return 1
    results = [install(f) for f in files]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
