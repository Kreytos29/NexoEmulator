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


from nexoemulator.settings import FPS_LIMITS, effective_refresh, window_size


def test_fps_limit_is_remembered_and_validated(tmp_path):
    path = tmp_path / "settings.json"
    s = Settings.load(path)
    assert s.fps_limit == 0  # 0 = sin límite (lo que dé el monitor)
    s.fps_limit = 60
    s.save()
    assert Settings.load(path).fps_limit == 60
    path.write_text('{"fps_limit": 77}')
    assert Settings.load(path).fps_limit == 0


def test_fps_limits_offered():
    assert [value for value, _label in FPS_LIMITS] == [0, 144, 120, 90, 60, 30]


def test_effective_refresh_never_above_the_monitor():
    assert effective_refresh(200.0, 0) == 200.0
    assert effective_refresh(200.0, 60) == 60
    assert effective_refresh(144.0, 200) == 144.0


def test_window_size_presets_fit_the_monitor():
    assert window_size("720p", 1920, 1080) == (1280, 720)
    assert window_size("1080p", 1920, 1080) == (1824, 1026)  # 95 %: con marco y barra, no se sale
    assert window_size("900p", 1366, 768) == (1297, 730)  # más grande que la pantalla: se ajusta
