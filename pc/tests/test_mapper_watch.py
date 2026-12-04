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


from nexoemulator.mapper_watch import map_slug, wanted_map

GAMES = {"com.nuevo.juego": ("Juego Nuevo", True), "com.android.settings": ("Settings", False)}


def test_new_game_gets_an_empty_map_ready_for_f10(tmp_path):
    user = tmp_path / "user"
    name, created = wanted_map("com.nuevo.juego", GAMES, [user], user)
    assert (name, created) == (map_slug("com.nuevo.juego"), True)
    text = (user / f"{name}.yaml").read_text(encoding="utf-8")
    assert "package: com.nuevo.juego" in text
    assert "title: Juego Nuevo" in text
    assert "controls: []" in text


def test_existing_map_is_reused_not_recreated(tmp_path):
    user = tmp_path / "user"
    wanted_map("com.nuevo.juego", GAMES, [user], user)
    assert wanted_map("com.nuevo.juego", GAMES, [user], user) == (map_slug("com.nuevo.juego"), False)


def test_apps_that_are_not_games_get_no_map(tmp_path):
    user = tmp_path / "user"
    assert wanted_map("com.android.settings", GAMES, [user], user) == (None, False)
    assert wanted_map("com.desconocido", GAMES, [user], user) == (None, False)
    assert not user.exists()


def test_slug_is_a_safe_file_name():
    assert map_slug("com.bandainamcoent.dblegends_ww") == "com_bandainamcoent_dblegends_ww"


from nexoemulator.mapper_watch import single_instance


def test_only_one_watcher_at_a_time(tmp_path):
    lock = tmp_path / "watch.lock"
    first = single_instance(lock)
    assert first is not None
    assert single_instance(lock) is None  # el segundo no arranca
    first.close()
    assert single_instance(lock) is not None


from nexoemulator.mapper_watch import mapper_command


def test_mapper_is_launched_with_click_as_touch_for_waydroid():
    command = mapper_command("dbl", "192.168.240.112:5555")
    assert command[1:] == ["-m", "keymap", "--map", "dbl", "--serial", "192.168.240.112:5555", "--click-touch"]
