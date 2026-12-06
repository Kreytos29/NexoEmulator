"""
FPS reales del juego que está al frente en Android (para el contador estilo MSI Afterburner).

SurfaceFlinger guarda los tiempos de presentación de los últimos 128 fotogramas de cada capa
(``dumpsys SurfaceFlinger --latency <capa>``, permitido sin root). Cada segundo se cuentan los
fotogramas nuevos de la capa de dibujo del juego (la ``(BLAST)``): eso son sus FPS de verdad,
no la frecuencia de la pantalla.
"""
from __future__ import annotations

import subprocess

PENDING = 9223372036854775807  # fotograma aún no presentado


def game_layer(layers: str, package: str) -> str | None:
    """La capa donde dibuja ``package`` (la «(BLAST)» de su actividad)."""
    for line in layers.splitlines():
        name = line.strip()
        if f"#{package}/" in name and "(BLAST)" in name:
            return name
    return None


def parse_latency(text: str) -> list[int]:
    """Tiempos de presentación (ns) de la salida de ``--latency``, sin huecos ni pendientes."""
    times = []
    for line in text.splitlines()[1:]:
        parts = line.split()
        if len(parts) == 3:
            present = int(parts[1])
            if present not in (0, PENDING):
                times.append(present)
    return times


class FpsMeter:
    """FPS a partir del tiempo entre los fotogramas nuevos desde la mirada anterior.

    No se cuentan fotogramas por segundo de reloj: SurfaceFlinger solo guarda 128, que a
    200 FPS son 0,64 s, y mirar más espaciado los perdería. El ritmo entre ellos es exacto."""

    def __init__(self):
        self.last_frame: int | None = None

    def update(self, times: list[int], now: float | None = None) -> int | None:
        if self.last_frame is None:
            self.last_frame = max(times) if times else 0
            return None
        fresh = sorted(t for t in times if t > self.last_frame)
        if not fresh:
            return 0  # el juego no dibujó nada nuevo (pausado o congelado)
        previous = self.last_frame
        self.last_frame = fresh[-1]
        # Intervalo desde el último fotograma conocido (si sigue en el búfer) o entre los nuevos.
        start, count = (previous, len(fresh)) if previous in times else (fresh[0], len(fresh) - 1)
        span = (fresh[-1] - start) / 1e9
        return round(count / span) if span > 0 and count > 0 else 0

    def reset(self) -> None:
        self.last_frame = None


def read_layer_times(serial: str, package: str) -> list[int] | None:
    """Tiempos de la capa del juego (None si no se encuentra la capa)."""
    def adb(*args: str) -> str:
        try:
            return subprocess.run(["adb", "-s", serial, "shell", *args], capture_output=True, text=True,
                                  timeout=3, stdin=subprocess.DEVNULL).stdout
        except subprocess.TimeoutExpired:
            return ""
    layer = game_layer(adb("dumpsys", "SurfaceFlinger", "--list"), package)
    if layer is None:
        return None
    return parse_latency(adb("dumpsys", "SurfaceFlinger", "--latency", f'"{layer}"'))
