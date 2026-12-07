"""
Contador de FPS (estilo MSI Afterburner) y panel de configuración de NexoEmulator.

Los dos viven dentro de la ventana del emulador (Hyprland anidado) como capas sobre Android:
el contador en la posición elegida, sin tocar los clics; el panel centrado, con secciones a la
izquierda como el de BlueStacks. Los abre la barra lateral (botón ⚙).
"""
from __future__ import annotations

import subprocess
import threading
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
import cairo  # noqa: E402
from gi.repository import GLib, Gtk, GtkLayerShell  # noqa: E402

from nexoemulator.controls import GameControls, reload_mapper  # noqa: E402
from nexoemulator.discord_presence import foreground_package, make_adb  # noqa: E402
from nexoemulator.fps import FpsMeter, read_layer_times  # noqa: E402
from nexoemulator.settings import (  # noqa: E402
    FPS_LIMITS, FPS_POSITIONS, WINDOW_SIZES, Android, Settings, fps_anchors, window_size,
)

ACCENT = "#E53935"
PANEL_CSS = b"""
.nexo-fps { background: rgba(10,10,11,0.72); border-radius: 8px; padding: 4px 10px;
            color: #7CFC7C; font-family: monospace; font-weight: 800; font-size: 16px; }
.nexo-panel { background: #121014; border: 1px solid rgba(229,57,53,0.35); border-radius: 18px; }
.nexo-nav { background: rgba(255,255,255,0.03); border-radius: 18px 0 0 18px; padding: 16px 10px; }
.nexo-nav .brand { font-size: 18px; font-weight: 800; color: #F6EDEE; margin: 2px 8px 16px 8px; }
.nexo-nav button { background: transparent; border: none; box-shadow: none; border-radius: 10px;
                   color: #C2A7AB; padding: 9px 12px; }
.nexo-nav button:hover { background: rgba(229,57,53,0.14); color: #F6EDEE; }
.nexo-nav button.selected { background: rgba(229,57,53,0.28); color: #F6EDEE; }
.nexo-page { padding: 20px 24px; color: #F6EDEE; }
.nexo-page .page-title { font-size: 20px; font-weight: 800; margin-bottom: 4px; }
.nexo-page .hint { color: #C2A7AB; font-size: 12px; }
.nexo-card { background: rgba(255,255,255,0.04); border-radius: 14px; padding: 12px 14px; }
.nexo-card .label { color: #F6EDEE; }
.nexo-card .sub { color: #C2A7AB; font-size: 12px; }
.nexo-card .value { color: #F6EDEE; font-weight: 800; }
.nexo-card .big { font-size: 28px; font-weight: 800; color: #7CFC7C; font-family: monospace; }
.nexo-page button { background: rgba(229,57,53,0.18); color: #F6EDEE; border: none; border-radius: 10px; padding: 6px 14px; }
.nexo-page button:hover { background: rgba(229,57,53,0.40); }
.nexo-page button.pos { min-width: 54px; min-height: 34px; padding: 2px; }
.nexo-page button.pos.selected { background: #E53935; }
.nexo-page button.close { background: transparent; padding: 2px 8px; }
.nexo-page scale trough { background: rgba(246,237,238,0.15); min-height: 6px; border-radius: 3px; }
.nexo-page scale highlight { background: #E53935; border-radius: 3px; }
.nexo-page scale value { color: #F6EDEE; }
.nexo-page switch:checked { background: #E53935; }
"""
SECTIONS = [
    ("performance", "speedometer-symbolic", "Rendimiento"),
    ("controls", "input-gaming-symbolic", "Controles"),
    ("display", "video-display-symbolic", "Pantalla"),
    ("sound", "audio-volume-high-symbolic", "Sonido"),
    ("system", "dialog-information-symbolic", "Sistema"),
]
POSITION_ARROWS = {"top-left": "↖", "top-center": "↑", "top-right": "↗",
                   "bottom-left": "↙", "bottom-center": "↓", "bottom-right": "↘"}


def _layer(window: Gtk.Window, keyboard: bool) -> None:
    window.set_app_paintable(True)
    visual = window.get_screen().get_rgba_visual()
    if visual is not None:
        window.set_visual(visual)
    GtkLayerShell.init_for_window(window)
    GtkLayerShell.set_layer(window, GtkLayerShell.Layer.OVERLAY)
    GtkLayerShell.set_exclusive_zone(window, -1)
    GtkLayerShell.set_keyboard_mode(
        window, GtkLayerShell.KeyboardMode.ON_DEMAND if keyboard else GtkLayerShell.KeyboardMode.NONE)


def _css(widget: Gtk.Widget, *classes: str) -> Gtk.Widget:
    for name in classes:
        widget.get_style_context().add_class(name)
    return widget


def _in_background(work, then=None) -> None:
    def task():
        result = work()
        if then:
            GLib.idle_add(lambda: (then(result), False)[1])
    threading.Thread(target=task, daemon=True).start()


# ------------------------------------------------------------- contador
class FpsOverlay:
    """El número de FPS del juego en la posición elegida (no recibe clics)."""

    EDGES = {"top": GtkLayerShell.Edge.TOP, "bottom": GtkLayerShell.Edge.BOTTOM,
             "left": GtkLayerShell.Edge.LEFT, "right": GtkLayerShell.Edge.RIGHT}

    def __init__(self, serial: str, position: str = "top-left"):
        self.serial = serial
        self.window = Gtk.Window()
        _layer(self.window, keyboard=False)
        GtkLayerShell.set_namespace(self.window, "nexoemulator-fps")
        self.label = _css(Gtk.Label(label="— FPS"), "nexo-fps")
        self.window.add(self.label)
        self.window.connect("realize", lambda w: w.input_shape_combine_region(cairo.Region()))  # clics pasan
        self.set_position(position)
        self.latest: int | None = None
        self.running = False

    def set_position(self, position: str) -> None:
        anchors = fps_anchors(position)
        for name, edge in self.EDGES.items():
            GtkLayerShell.set_anchor(self.window, edge, name in anchors)
            GtkLayerShell.set_margin(self.window, edge, 12)

    def show(self) -> None:
        if self.running:
            return
        self.running = True
        self.window.show_all()
        threading.Thread(target=self._measure, daemon=True).start()

    def hide(self) -> None:
        self.running = False
        self.window.hide()

    def _measure(self) -> None:
        adb = make_adb(self.serial)
        meter, package = FpsMeter(), None
        while self.running:
            try:
                current = foreground_package(adb("shell", "dumpsys", "activity", "activities"))
            except Exception:  # noqa: BLE001 - Android cerrándose
                current = None
            if current != package:
                package, self.latest = current, None
                meter.reset()
            times = read_layer_times(self.serial, package) if package else None
            self.latest = meter.update(times) if times is not None else None
            GLib.idle_add(self.label.set_text, f"{self.latest} FPS" if self.latest is not None else "— FPS")
            time.sleep(1)


# --------------------------------------------------------------- panel
class SettingsPanel:
    """Tarjeta de configuración con secciones (estilo BlueStacks), centrada sobre Android."""

    def __init__(self, serial: str, settings: Settings, fps: FpsOverlay):
        self.serial = serial
        self.android, self.settings, self.fps = Android(serial), settings, fps
        self.controls: GameControls | None = None
        self.window = Gtk.Window()
        _layer(self.window, keyboard=True)
        GtkLayerShell.set_namespace(self.window, "nexoemulator-panel")
        self.window.connect("key-press-event", lambda _w, e: e.keyval == 0xff1b and self.hide())  # Esc
        root = _css(Gtk.Box(), "nexo-panel")
        root.set_size_request(720, 500)
        self.window.add(root)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=120)
        self.nav_buttons: dict[str, Gtk.Button] = {}
        root.pack_start(self._nav(), False, False, 0)
        root.pack_start(self.stack, True, True, 0)
        for key, _icon, title in SECTIONS:
            self.stack.add_named(getattr(self, f"_page_{key}")(title), key)
        self._select("performance")

    # ------------------------------------------------------------ armado
    def _nav(self) -> Gtk.Box:
        nav = _css(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4), "nexo-nav")
        nav.set_size_request(190, -1)
        brand = _css(Gtk.Label(xalign=0), "brand")
        brand.set_markup(f'Nexo<span foreground="{ACCENT}">Emulator</span>')
        nav.pack_start(brand, False, False, 0)
        theme = Gtk.IconTheme.get_default()
        for key, icon, title in SECTIONS:
            button = Gtk.Button()
            row = Gtk.Box(spacing=10)
            if theme.has_icon(icon):
                row.pack_start(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU), False, False, 0)
            row.pack_start(Gtk.Label(label=title, xalign=0), True, True, 0)
            button.add(row)
            button.set_can_focus(False)
            button.connect("clicked", lambda _b, k=key: self._select(k))
            self.nav_buttons[key] = button
            nav.pack_start(button, False, False, 0)
        nav.pack_end(_css(Gtk.Label(label="Esc para cerrar", xalign=0), "hint"), False, False, 0)
        return nav

    def _select(self, key: str) -> None:
        self.stack.set_visible_child_name(key)
        for name, button in self.nav_buttons.items():
            context = button.get_style_context()
            (context.add_class if name == key else context.remove_class)("selected")
        if key == "controls":
            self._load_controls()

    def _page(self, title: str, hint: str = "") -> Gtk.Box:
        page = _css(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12), "nexo-page")
        header = Gtk.Box()
        header.pack_start(_css(Gtk.Label(label=title, xalign=0), "page-title"), True, True, 0)
        close = _css(Gtk.Button(label="✕"), "close")
        close.connect("clicked", lambda _b: self.hide())
        header.pack_end(close, False, False, 0)
        page.pack_start(header, False, False, 0)
        if hint:
            page.pack_start(_css(Gtk.Label(label=hint, xalign=0, wrap=True), "hint"), False, False, 0)
        return page

    def _card(self, page: Gtk.Box, title: str, widget: Gtk.Widget | None = None, sub: str = "") -> Gtk.Box:
        card = _css(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6), "nexo-card")
        row = Gtk.Box(spacing=12)
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        texts.pack_start(_css(Gtk.Label(label=title, xalign=0), "label"), False, False, 0)
        if sub:
            texts.pack_start(_css(Gtk.Label(label=sub, xalign=0, wrap=True), "sub"), False, False, 0)
        row.pack_start(texts, True, True, 0)
        if widget is not None:
            row.pack_end(widget, False, False, 0)
        card.pack_start(row, False, False, 0)
        page.pack_start(card, False, False, 0)
        return card

    @staticmethod
    def _scale(low: float, high: float, step: float, digits: int, width: int = 240) -> Gtk.Scale:
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, step)
        scale.set_digits(digits)
        scale.set_size_request(width, -1)
        scale.set_value_pos(Gtk.PositionType.RIGHT)
        return scale

    # ------------------------------------------------------- secciones
    def _page_performance(self, title: str) -> Gtk.Box:
        page = self._page(title, "Mira a cuántos FPS va de verdad el juego y dónde quieres el contador.")
        self.fps_switch = Gtk.Switch(active=self.settings.show_fps, valign=Gtk.Align.CENTER)
        self.fps_switch.connect("notify::active", self._toggle_fps)
        self._card(page, "Mostrar FPS en pantalla", self.fps_switch, "Un contador pequeño sobre el juego, como MSI Afterburner.")
        grid = Gtk.Grid(column_spacing=6, row_spacing=6)
        self.position_buttons: dict[str, Gtk.Button] = {}
        for index, (key, label) in enumerate(FPS_POSITIONS):
            button = _css(Gtk.Button(label=POSITION_ARROWS[key]), "pos")
            button.set_tooltip_text(label)
            button.connect("clicked", lambda _b, k=key: self._set_position(k))
            self.position_buttons[key] = button
            grid.attach(button, index % 3, index // 3, 1, 1)
        self._card(page, "Posición del contador", grid, "Esquinas o centro, arriba o abajo.")
        self._mark_position()
        limit = Gtk.ComboBoxText(valign=Gtk.Align.CENTER)
        for value, label in FPS_LIMITS:
            limit.append(str(value), label)
        limit.set_active_id(str(self.settings.fps_limit))
        limit.connect("changed", self._set_fps_limit)
        self._card(page, "Límite de FPS", limit,
                   "Android no dibuja más rápido que esto. Se aplica al volver a abrir el emulador.")
        live = Gtk.Box(spacing=24)
        self.fps_value = _css(Gtk.Label(label="—"), "big")
        self.hz_value = _css(Gtk.Label(label="—"), "value")
        for caption, value in (("FPS del juego", self.fps_value), ("Frecuencia de la pantalla", self.hz_value)):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.pack_start(_css(Gtk.Label(label=caption, xalign=0), "sub"), False, False, 0)
            box.pack_start(value, False, False, 0)
            live.pack_start(box, False, False, 0)
        self._card(page, "Ahora mismo").pack_start(live, False, False, 0)
        return page

    def _page_controls(self, title: str) -> Gtk.Box:
        page = self._page(title, "Sensibilidad del mapeador para el juego que tienes abierto.")
        self.controls_game = _css(Gtk.Label(label="…", xalign=0), "value")
        self._card(page, "Juego", self.controls_game)
        self.cursor_speed = self._scale(0.2, 3.0, 0.05, 2)
        self.cursor_card = self._card(page, "Velocidad del cursor", self.cursor_speed,
                                      "La flecha que dibuja el mapeador en el juego (1 = como tu ratón).")
        self.free_mouse = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.free_mouse_card = self._card(page, "Ratón libre", self.free_mouse,
                                          "Con el mapeador encendido usas tu ratón normal (sale de la ventana, "
                                          "llega a la barra) sin pulsar F1. Los clics sobre el juego son toques.")
        self.aim_x = self._scale(0.05, 2.0, 0.01, 2)
        self.aim_y = self._scale(0.05, 2.0, 0.01, 2)
        self.aim_card = self._card(page, "Sensibilidad de la cámara", None,
                                   "Horizontal y vertical, para juegos de disparos (modo mira, F1).")
        for caption, scale in (("Horizontal", self.aim_x), ("Vertical", self.aim_y)):
            row = Gtk.Box(spacing=12)
            row.pack_start(_css(Gtk.Label(label=caption, xalign=0), "sub"), True, True, 0)
            row.pack_end(scale, False, False, 0)
            self.aim_card.pack_start(row, False, False, 0)
        actions = Gtk.Box(spacing=8)
        self.save_controls = Gtk.Button(label="Guardar")
        self.save_controls.connect("clicked", lambda _b: self._save_controls())
        editor = Gtk.Button(label="Editor de controles (F10)")
        editor.connect("clicked", lambda _b: self._open_editor())
        actions.pack_end(self.save_controls, False, False, 0)
        actions.pack_end(editor, False, False, 0)
        page.pack_end(actions, False, False, 0)
        return page

    def _page_display(self, title: str) -> Gtk.Box:
        page = self._page(title, "Cómo se abre el emulador y tamaño de la interfaz de Android.")
        start = Gtk.Switch(active=self.settings.start_fullscreen, valign=Gtk.Align.CENTER)
        start.connect("notify::active", self._toggle_start_fullscreen)
        self._card(page, "Abrir en pantalla completa", start,
                   "Apagado: el emulador se abre en modo ventana (con la barra a la derecha).")
        sizes = Gtk.Box(spacing=6)
        for key, _size in WINDOW_SIZES:
            button = Gtk.Button(label=key)
            button.connect("clicked", lambda _b, k=key: self._resize_window(k))
            sizes.pack_start(button, False, False, 0)
        self._card(page, "Tamaño de la ventana", sizes, "Pasa a modo ventana con ese tamaño, centrada.")
        self.dpi = self._scale(120, 400, 10, 0)
        self.dpi.connect("button-release-event", lambda *_: self._apply_dpi())
        self._card(page, "Densidad (DPI)", self.dpi, "Más = todo se ve más grande; menos = cabe más en pantalla.")
        reset = Gtk.Button(label="Restablecer")
        reset.connect("clicked", lambda _b: _in_background(lambda: self.android.set_density(None),
                                                           lambda _r: self.refresh()))
        self._card(page, "Densidad de fábrica", reset)
        return page

    def _page_sound(self, title: str) -> Gtk.Box:
        page = self._page(title, "Volumen de Android (también con Ctrl+Alt+↑/↓/M).")
        self.volume = self._scale(0, 15, 1, 0)
        self.volume.connect("value-changed", lambda s: _in_background(lambda: self.android.set_volume(int(s.get_value()))))
        self._card(page, "Volumen", self.volume)
        return page

    def _page_system(self, title: str) -> Gtk.Box:
        page = self._page(title, "Cómo se ve tu Android por dentro.")
        self.info_values = {}
        for name, sub in (("Android", ""), ("Modelo", "Lo que ven los juegos."),
                          ("Traducción ARM", "Permite abrir juegos hechos para celulares.")):
            label = _css(Gtk.Label(label="…"), "value")
            self.info_values[name] = label
            self._card(page, name, label, sub)
        shortcuts = Gtk.Box(spacing=6)
        for label, action in (("Ajustes de Android", self._android_settings),
                              ("Carpeta de capturas", lambda: self._desktop("xdg-open ~/Imágenes/NexoEmulator")),
                              ("Instalar APK", lambda: self._desktop("nexoemulator-install"))):
            button = Gtk.Button(label=label)
            button.connect("clicked", lambda _b, a=action: a())
            shortcuts.pack_start(button, False, False, 0)
        self._card(page, "Accesos rápidos").pack_start(shortcuts, False, False, 0)
        return page

    # --------------------------------------------------------- acciones
    def _toggle_fps(self, switch, _param) -> None:
        self.settings.show_fps = switch.get_active()
        self.settings.save()
        self.fps.show() if self.settings.show_fps else self.fps.hide()

    def _toggle_start_fullscreen(self, switch, _param) -> None:
        self.settings.start_fullscreen = switch.get_active()
        self.settings.save()

    def _set_fps_limit(self, combo) -> None:
        self.settings.fps_limit = int(combo.get_active_id() or 0)
        self.settings.save()

    def _resize_window(self, preset: str) -> None:
        from nexoemulator import sidebar as host  # noqa: PLC0415 (Hyprland del escritorio)
        window = host.outer_window(host.hypr("clients") or [])
        monitor = next((m for m in host.hypr("monitors") or [] if m.get("id") == (window or {}).get("monitor")), None)
        if window is None or monitor is None:
            return
        address = f'address:{window["address"]}'
        if window.get("fullscreen"):
            host.dispatch(f'hl.dsp.window.fullscreen({{ mode = "fullscreen", window = "{address}" }})')
        width, height = window_size(preset, monitor["width"], monitor["height"])
        x = monitor["x"] + (monitor["width"] - width) // 2
        y = monitor["y"] + (monitor["height"] - height) // 2
        host.dispatch(f'hl.dsp.window.float({{ action = "on", window = "{address}" }})')
        host.dispatch(f'hl.dsp.window.resize({{ x = {width}, y = {height}, window = "{address}" }})')
        host.dispatch(f'hl.dsp.window.move({{ x = {x}, y = {y}, relative = false, window = "{address}" }})')

    def _android_settings(self) -> None:
        self.hide()
        _in_background(lambda: self.android.shell("am", "start", "-a", "android.settings.SETTINGS"))

    def _desktop(self, command: str) -> None:
        from nexoemulator import sidebar as host  # noqa: PLC0415
        host.run_on_desktop(command)

    def _set_position(self, key: str) -> None:
        self.settings.fps_position = key
        self.settings.save()
        self.fps.set_position(key)
        self._mark_position()

    def _mark_position(self) -> None:
        for key, button in self.position_buttons.items():
            context = button.get_style_context()
            (context.add_class if key == self.settings.fps_position else context.remove_class)("selected")

    def _apply_dpi(self) -> bool:
        value = int(self.dpi.get_value())
        _in_background(lambda: self.android.set_density(value))
        return False

    def _load_controls(self) -> None:
        adb = make_adb(self.serial)

        def work():
            try:
                package = foreground_package(adb("shell", "dumpsys", "activity", "activities"))
            except Exception:  # noqa: BLE001
                package = None
            return GameControls.load(package)

        def show(controls):
            self.controls = controls
            has = controls is not None
            self.controls_game.set_text(controls.title if has else "Abre un juego para ajustar sus controles")
            for widget in (self.cursor_card, self.free_mouse_card, self.save_controls):
                widget.set_sensitive(has)
            if has:
                self.cursor_speed.set_value(controls.cursor_speed)
                self.free_mouse.set_active(controls.free_mouse)
            aim = controls.aim_sensitivity if has else None
            self.aim_card.set_visible(aim is not None)
            if aim:
                self.aim_x.set_value(aim[0])
                self.aim_y.set_value(aim[1])
        _in_background(work, show)

    def _save_controls(self) -> None:
        controls = self.controls
        if controls is None:
            return
        controls.cursor_speed = self.cursor_speed.get_value()
        controls.free_mouse = self.free_mouse.get_active()
        if controls.aim_sensitivity is not None:
            controls.aim_sensitivity = (self.aim_x.get_value(), self.aim_y.get_value())
        _in_background(lambda: (controls.save(), reload_mapper()))
        self.save_controls.set_label("Guardado ✓")
        GLib.timeout_add(1500, lambda: (self.save_controls.set_label("Guardar"), False)[1])

    def _open_editor(self) -> None:
        self.hide()
        subprocess.Popen(["ydotool", "key", "68:1", "68:0"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def refresh(self) -> bool:
        """Lee de Android los valores actuales (en otro hilo) y los pone en el panel."""
        def work():
            return self.android.density(), self.android.volume(), self.android.refresh(), self.android.info()

        def show(values):
            density, volume, hz, info = values
            if density:
                self.dpi.set_value(density[0])
            if volume:
                self.volume.set_range(0, volume[1])
                self.volume.set_value(volume[0])
            self.hz_value.set_text(f"{hz} Hz" if hz else "—")
            for name, value in info.items():
                self.info_values[name].set_text(value or "—")
        _in_background(work, show)
        return False

    def _tick_fps(self) -> bool:
        if not self.window.get_visible():
            return False
        latest = self.fps.latest
        self.fps_value.set_text(f"{latest}" if latest is not None else ("—" if self.fps.running else "apagado"))
        return True

    # ---------------------------------------------------- mostrar/ocultar
    def toggle(self) -> None:
        self.hide() if self.window.get_visible() else self.show()

    def show(self) -> None:
        self.window.show_all()
        self._load_controls()  # vuelve a mostrar u ocultar la cámara según el juego
        self.refresh()
        GLib.timeout_add(500, self._tick_fps)

    def hide(self) -> bool:
        self.window.hide()
        return True
