"""
Los controles (mapa del mapeador de NexoHub) del juego que está al frente, para ajustarlos desde
el panel de configuración: velocidad del cursor propio y sensibilidad de la cámara.

Se leen con el modelo de NexoHub (mismas validaciones y límites) y se guardan como copia del
usuario en ``~/.config/nexohub/keymaps``: los mapas de fábrica nunca se modifican.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import yaml

from nexoemulator.mapper_watch import MAP_DIRS, NEXOHUB_DIR, USER_MAP_DIR

if str(NEXOHUB_DIR) not in sys.path:
    sys.path.insert(0, str(NEXOHUB_DIR))
from keymap import model  # noqa: E402  (NexoHub)


def _find_map(package: str, directories: list[Path]) -> Path | None:
    for directory in directories:
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.yaml")):
            try:
                data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError):
                continue
            if isinstance(data, dict) and data.get("package") == package:
                return path
    return None


class GameControls:
    def __init__(self, keymap, user_dir: Path):
        self.keymap = keymap
        self.user_dir = user_dir

    @classmethod
    def load(cls, package: str | None, directories: list[Path] = MAP_DIRS,
             user_dir: Path = USER_MAP_DIR) -> "GameControls | None":
        path = _find_map(package, directories) if package else None
        if path is None:
            return None
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return cls(model.Keymap.from_dict(path.stem, data), user_dir)

    @property
    def title(self) -> str:
        return self.keymap.display_name

    @property
    def name(self) -> str:
        return self.keymap.name

    @property
    def cursor_speed(self) -> float:
        return self.keymap.cursor_speed

    @cursor_speed.setter
    def cursor_speed(self, value: float) -> None:
        low, high = model.CURSOR_SPEED_RANGE
        self.keymap.cursor_speed = min(max(float(value), low), high)

    @property
    def free_mouse(self) -> bool:
        """Ratón libre con el mapeador encendido (sin F1): el ratón real, Android tapado."""
        return self.keymap.free_mouse

    @free_mouse.setter
    def free_mouse(self, value: bool) -> None:
        self.keymap.free_mouse = bool(value)

    @property
    def aim_sensitivity(self) -> tuple[float, float] | None:
        aim = self.keymap.aim()
        return (aim.sensitivity, aim.sensitivity_y) if aim else None

    @aim_sensitivity.setter
    def aim_sensitivity(self, value: tuple[float, float]) -> None:
        aim = self.keymap.aim()
        if aim:
            aim.sensitivity, aim.sensitivity_y = float(value[0]), float(value[1])

    def save(self) -> None:
        self.user_dir.mkdir(parents=True, exist_ok=True)
        with open(self.user_dir / f"{self.keymap.name}.yaml", "w", encoding="utf-8") as fh:
            fh.write("# Mapa de teclas de NexoHub (ajustado desde el panel de NexoEmulator).\n")
            yaml.safe_dump(self.keymap.to_dict(), fh, allow_unicode=True, sort_keys=False)


def reload_mapper() -> None:
    """El mapeador lee el mapa al arrancar: se reinicia (el vigilante lo vuelve a lanzar en ~1,5 s)."""
    subprocess.run(["pkill", "-f", "^/usr/bin/python3 -m keymap --map"], capture_output=True)
