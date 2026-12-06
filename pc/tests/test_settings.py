from nexoemulator.settings import (
    Settings, arm_translation_name, parse_density, parse_refresh, parse_volume,
)


def test_settings_are_remembered(tmp_path):
    path = tmp_path / "settings.json"
    s = Settings.load(path)
    assert s.show_fps is False  # por defecto apagado
    s.show_fps = True
    s.save()
    assert Settings.load(path).show_fps is True


def test_broken_settings_file_falls_back_to_defaults(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{no es json")
    assert Settings.load(path).show_fps is False


def test_density_uses_the_override_when_there_is_one():
    assert parse_density("Physical density: 213\n") == (213, 213)
    assert parse_density("Physical density: 213\nOverride density: 280\n") == (280, 213)


def test_volume():
    assert parse_volume("[V] Connecting to AudioService\n[V] volume is 10 in range [0..15]\n") == (10, 15)
    assert parse_volume("") is None


def test_refresh_rate():
    assert parse_refresh("  mDefaultModeId=1\n fps=200.0 \n refreshRate=200.0") == 200


def test_arm_translation_name():
    assert arm_translation_name("libhoudini.so") == "libhoudini (Intel)"
    assert arm_translation_name("libndk_translation.so") == "libndk (Google)"
    assert arm_translation_name("0") == "ninguna"


from nexoemulator.settings import FPS_POSITIONS, fps_anchors


def test_fps_position_is_remembered_and_validated(tmp_path):
    path = tmp_path / "settings.json"
    s = Settings.load(path)
    assert s.fps_position == "top-left"
    s.fps_position = "bottom-right"
    s.save()
    assert Settings.load(path).fps_position == "bottom-right"
    path.write_text('{"fps_position": "en-la-luna"}')
    assert Settings.load(path).fps_position == "top-left"


def test_six_positions_like_msi_afterburner():
    assert [key for key, _label in FPS_POSITIONS] == [
        "top-left", "top-center", "top-right", "bottom-left", "bottom-center", "bottom-right"]


def test_anchors_for_each_position():
    assert fps_anchors("top-left") == {"top", "left"}
    assert fps_anchors("bottom-right") == {"bottom", "right"}
    assert fps_anchors("top-center") == {"top"}  # sin izquierda ni derecha = centrado
    assert fps_anchors("bottom-center") == {"bottom"}


def test_start_mode_is_remembered(tmp_path):
    path = tmp_path / "settings.json"
    s = Settings.load(path)
    assert s.start_fullscreen is True  # por defecto, como hasta ahora
    s.start_fullscreen = False
    s.save()
    assert Settings.load(path).start_fullscreen is False
