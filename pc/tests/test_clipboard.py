from nexoemulator.clipboard import should_copy, wayland_socket


def test_copies_new_text_to_the_other_side():
    assert should_copy("hola", other="")


def test_does_not_bounce_back_what_it_just_copied():
    # el lado de destino ya tiene ese texto (lo puso el propio puente): no hay bucle
    assert not should_copy("hola", other="hola")


def test_ignores_empty_clipboard():
    assert not should_copy("", other="algo")


def test_finds_the_wayland_socket_of_the_nested_hyprland():
    instances = [{"instance": "aaa", "wl_socket": "wayland-1"}, {"instance": "bbb", "wl_socket": "wayland-2"}]
    assert wayland_socket(instances, "bbb") == "wayland-2"
    assert wayland_socket(instances, "zzz") is None
