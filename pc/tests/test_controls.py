import yaml

from nexoemulator.controls import GameControls

AIM = {"kind": "aim", "x": 0.6, "y": 0.4, "radius": 0.4, "sensitivity": 0.5, "sensitivity_y": 0.4}


def write_map(folder, name, package, controls, cursor_speed=1.0):
    folder.mkdir(parents=True, exist_ok=True)
    data = {"title": name.upper(), "package": package, "cursor_speed": cursor_speed, "controls": controls}
    (folder / f"{name}.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")


def test_reads_the_map_of_the_game_in_front(tmp_path):
    write_map(tmp_path / "presets", "ff", "com.ff", [AIM], cursor_speed=1.2)
    controls = GameControls.load("com.ff", [tmp_path / "user", tmp_path / "presets"], tmp_path / "user")
    assert controls.title == "FF"
    assert controls.cursor_speed == 1.2
    assert controls.aim_sensitivity == (0.5, 0.4)


def test_saves_changes_as_the_users_own_copy(tmp_path):
    write_map(tmp_path / "presets", "ff", "com.ff", [AIM])
    dirs, user = [tmp_path / "user", tmp_path / "presets"], tmp_path / "user"
    controls = GameControls.load("com.ff", dirs, user)
    controls.cursor_speed = 1.8
    controls.aim_sensitivity = (0.9, 0.7)
    controls.save()
    assert (user / "ff.yaml").exists()  # el de fábrica no se toca
    again = GameControls.load("com.ff", dirs, user)
    assert again.cursor_speed == 1.8 and again.aim_sensitivity == (0.9, 0.7)


def test_game_without_camera_has_no_camera_sensitivity(tmp_path):
    write_map(tmp_path / "presets", "dbl", "com.dbl", [])
    controls = GameControls.load("com.dbl", [tmp_path / "presets"], tmp_path / "user")
    assert controls.aim_sensitivity is None


def test_no_map_for_the_app_in_front(tmp_path):
    assert GameControls.load("com.otra", [tmp_path / "presets"], tmp_path / "user") is None


def test_free_mouse_is_saved(tmp_path):
    write_map(tmp_path / "user", "dbl", "com.dbl", [])
    controls = GameControls.load("com.dbl", [tmp_path / "user"], user_dir=tmp_path / "user")
    assert controls.free_mouse is False
    controls.free_mouse = True
    controls.save()
    again = GameControls.load("com.dbl", [tmp_path / "user"], user_dir=tmp_path / "user")
    assert again.free_mouse is True
