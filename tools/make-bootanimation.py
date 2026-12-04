#!/usr/bin/env python3
"""
Genera assets/bootanimation.zip: la animación de arranque de Android con el logo de NexoEmulator.

  part0 (una vez): la «N» aparece con un brillo que crece.
  part1 (en bucle hasta que Android arranca): la «N» late suavemente y «Cargando» con puntos.

Formato de Android: un ZIP **sin compresión** con desc.txt y carpetas de PNG numerados.
Uso: python3 -I tools/make-bootanimation.py   (requiere rsvg-convert)
"""
import math
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "bootanimation.zip"
SIZE = 720  # cuadrado: Android lo centra en cualquier ventana (1920x1080, 908x1038…)
FPS = 30
BG = "#0A0A0B"

TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 720 720">
  <defs>
    <linearGradient id="n" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#FF5252"/><stop offset="1" stop-color="#C62828"/>
    </linearGradient>
    <filter id="glow" filterUnits="userSpaceOnUse" x="0" y="0" width="720" height="720">
      <feGaussianBlur in="SourceGraphic" stdDeviation="{blur:.2f}" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <rect width="720" height="720" fill="{bg}"/>
  <g opacity="{alpha:.3f}" filter="url(#glow)">
    <g transform="translate(360 300) scale({scale:.4f}) translate(-54 -54)">
      <path fill="url(#n)" d="M36,32h9l18,28V32h9v44h-9L45,48v28h-9z"/>
    </g>
  </g>
  <text x="360" y="560" text-anchor="middle" font-family="sans-serif" font-size="44" font-weight="700"
        opacity="{text_alpha:.3f}"><tspan fill="#F6EDEE">Nexo</tspan><tspan fill="#E53935">Emulator</tspan></text>
  <text x="360" y="615" text-anchor="middle" font-family="sans-serif" font-size="24" fill="#C2A7AB"
        opacity="{text_alpha:.3f}">{loading}</text>
</svg>"""


def render(svg: str, path: Path) -> None:
    subprocess.run(["rsvg-convert", "-w", str(SIZE), "-h", str(SIZE), "-o", str(path)],
                   input=svg.encode(), check=True)


def frame(alpha, blur, scale, text_alpha, loading):
    return TEMPLATE.format(s=SIZE, bg=BG, alpha=alpha, blur=blur, scale=scale, text_alpha=text_alpha, loading=loading)


def main() -> int:
    if not shutil.which("rsvg-convert"):
        print("Falta rsvg-convert (paquete librsvg).", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        part0, part1 = tmp / "part0", tmp / "part1"
        part0.mkdir()
        part1.mkdir()
        intro = 24  # 0,8 s
        for i in range(intro):
            t = (i + 1) / intro
            ease = 1 - (1 - t) ** 3
            render(frame(ease, 4 + 22 * ease, 4.2 + 0.6 * ease, max(0.0, (t - 0.5) * 2), ""), part0 / f"{i:03d}.png")
        loop = 60  # 2 s por ciclo
        for i in range(loop):
            pulse = (1 - math.cos(2 * math.pi * i / loop)) / 2  # 0 → 1 → 0
            dots = "." * (1 + (i * 3 // loop))
            render(frame(1.0, 26 + 20 * pulse, 4.8 + 0.12 * pulse, 1.0, f"Cargando{dots}"), part1 / f"{i:03d}.png")
        (tmp / "desc.txt").write_text(f"{SIZE} {SIZE} {FPS}\nc 1 0 part0 {BG}\nc 0 0 part1 {BG}\n")
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_STORED) as zf:
            zf.write(tmp / "desc.txt", "desc.txt")
            for part in (part0, part1):
                for png in sorted(part.iterdir()):
                    zf.write(png, f"{part.name}/{png.name}")
    print(f"{OUT} ({OUT.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
