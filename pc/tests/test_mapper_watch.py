from pathlib import Path

from nexoemulator.mapper_watch import map_for_package


def write(directory: Path, name: str, package: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{name}.yaml").write_text(f"title: {name}\npackage: {package}\ncontrols: []\n", encoding="utf-8")


def test_finds_map_by_package(tmp_path):
    write(tmp_path / "presets", "dbl", "com.bandainamcoent.dblegends_ww")
    assert map_for_package("com.bandainamcoent.dblegends_ww", [tmp_path / "presets"]) == "dbl"


def test_user_map_wins_over_preset(tmp_path):
    write(tmp_path / "user", "mi_dbl", "com.bandainamcoent.dblegends_ww")
    write(tmp_path / "presets", "dbl", "com.bandainamcoent.dblegends_ww")
    assert map_for_package("com.bandainamcoent.dblegends_ww", [tmp_path / "user", tmp_path / "presets"]) == "mi_dbl"


def test_no_map_for_other_apps(tmp_path):
    write(tmp_path / "presets", "dbl", "com.bandainamcoent.dblegends_ww")
    assert map_for_package("com.android.settings", [tmp_path / "presets"]) is None
    assert map_for_package(None, [tmp_path / "presets"]) is None


def test_missing_directories_are_ignored(tmp_path):
    assert map_for_package("x.y", [tmp_path / "no_existe"]) is None
