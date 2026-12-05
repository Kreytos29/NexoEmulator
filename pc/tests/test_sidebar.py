from datetime import datetime
from pathlib import Path

from nexoemulator.sidebar_logic import action_command, screenshot_path, sidebar_target

MONITORS = [{"name": "HDMI-A-1", "id": 0, "activeWorkspace": {"id": 3}, "specialWorkspace": {"id": 0}}]


def client(workspace=3, fullscreen=0, cls="Waydroid", monitor=0):
    return {"class": cls, "initialClass": cls, "workspace": {"id": workspace}, "fullscreen": fullscreen,
            "monitor": monitor, "at": [0, 0], "size": [1800, 1080], "mapped": True, "hidden": False}


def test_shows_next_to_a_windowed_emulator_on_the_visible_workspace():
    assert sidebar_target([client()], MONITORS) == "HDMI-A-1"


def test_hidden_in_fullscreen_like_bluestacks():
    assert sidebar_target([client(fullscreen=2)], MONITORS) is None


def test_hidden_on_other_workspaces():
    assert sidebar_target([client(workspace=5)], MONITORS) is None


def test_hidden_without_emulator():
    assert sidebar_target([client(cls="foot")], MONITORS) is None
    assert sidebar_target([], MONITORS) is None


def test_android_buttons_use_adb_keyevents():
    assert action_command("home", "s:1") == ["adb", "-s", "s:1", "shell", "input", "keyevent", "KEYCODE_HOME"]
    assert action_command("back", "s:1")[-1] == "KEYCODE_BACK"
    assert action_command("recents", "s:1")[-1] == "KEYCODE_APP_SWITCH"


def test_mapper_buttons_press_its_keys():
    assert action_command("editor", "s:1") == ["ydotool", "key", "68:1", "68:0"]  # F10
    assert action_command("keys", "s:1") == ["ydotool", "key", "65:1", "65:0"]  # F7


def test_volume_and_install_reuse_the_existing_commands():
    assert action_command("vol_up", "s:1") == ["nexoemulator-volume", "up"]
    assert action_command("vol_down", "s:1") == ["nexoemulator-volume", "down"]
    assert action_command("install", "s:1") == ["nexoemulator-install"]


def test_screenshot_file_name(tmp_path):
    path = screenshot_path(tmp_path, datetime(2026, 12, 5, 13, 4, 9))
    assert path == tmp_path / "NexoEmulator_2026-12-05_13-04-09.png"


from nexoemulator.sidebar_logic import panel_geometry

MON = {"x": 0, "y": 0, "width": 1920, "height": 1080, "reserved": [60, 10, 10, 10]}  # Caelestia: barra izquierda 60


def win(x, y, w, h):
    return {"at": [x, y], "size": [w, h]}


def test_panel_sticks_to_the_right_side_of_the_window():
    assert panel_geometry(win(200, 100, 1200, 700), MON, 58) == (1400, 100, 700, "right")


def test_panel_goes_left_when_the_window_touches_the_right_edge():
    # 1860 + 58 > 1910 (borde menos lo reservado): a la izquierda de la ventana
    assert panel_geometry(win(700, 100, 1160, 700), MON, 58) == (642, 100, 700, "left")


def test_panel_never_covers_the_caelestia_bar():
    # sin sitio a ningún lado: dentro de la ventana, en su borde derecho
    assert panel_geometry(win(70, 10, 1840, 1060), MON, 58) == (1852, 10, 1060, "inside")


def test_panel_follows_the_monitor_offset():
    mon2 = dict(MON, x=1920)
    assert panel_geometry(win(2120, 100, 1200, 700), mon2, 58)[0] == 3320
