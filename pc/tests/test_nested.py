from nexoemulator.nested import nested_config, new_signature


def test_config_uses_the_monitor_refresh_so_android_runs_at_200hz():
    text = nested_config(1920, 1080, 200.0, "sweet-cursors", 24)
    assert 'mode = "1920x1080@200"' in text


def test_config_has_no_gaps_borders_or_animations():
    text = nested_config(1920, 1080, 200.0, "sweet-cursors", 24)
    assert "gaps_in = 0" in text and "gaps_out = 0" in text and "border_size = 0" in text
    assert "animations = { enabled = false }" in text


def test_config_uses_the_same_cursor_as_the_desktop():
    text = nested_config(1920, 1080, 200.0, "sweet-cursors", 24)
    assert 'hl.env("XCURSOR_THEME", "sweet-cursors")' in text
    assert 'hl.env("XCURSOR_SIZE", "24")' in text


def test_refresh_is_rounded_to_whole_hz():
    assert 'mode = "2560x1440@144"' in nested_config(2560, 1440, 143.856, "Adwaita", 24)


def test_new_signature_is_the_hyprland_that_just_started():
    before = {"aaa_1", "bbb_2"}
    assert new_signature(before, {"aaa_1", "bbb_2", "ccc_3"}) == "ccc_3"
    assert new_signature(before, before) is None


def test_no_start_hyprland_warning_inside_the_emulator_window():
    assert "disable_watchdog_warning = true" in nested_config(1920, 1080, 200.0, "sweet-cursors", 24)
