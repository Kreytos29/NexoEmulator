"""
Contador de FPS (estilo MSI Afterburner) y panel de configuración de NexoEmulator.

Los dos viven dentro de la ventana del emulador (Hyprland anidado) como capas sobre Android:
el contador en la esquina superior izquierda, sin tocar los clics; el panel centrado, como una
tarjeta. Los abre la barra lateral (botón ⚙).
"""
from __future__ import annotations

import threading
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
import cairo  # noqa: E402
from gi.repository import GLib, Gtk, GtkLayerShell  # noqa: E402

from nexoemulator.discord_presence import foreground_package, make_adb  # noqa: E402
from nexoemulator.fps import FpsMeter, read_layer_times  # noqa: E402
from nexoemulator.settings import Android, Settings  # noqa: E402

PANEL_CSS = b"""
.nexo-fps { background: rgba(10,10,11,0.72); border-radius: 8px; padding: 4px 10px;
            color: #7CFC7C; font-family: monospace; font-weight: 800; font-size: 16px; }
.nexo-panel { background: linear-gradient(180deg, #121014, #1C0B0D); border: 1px solid rgba(229,57,53,0.35);
              border-radius: 18px; padding: 18px 22px; color: #F6EDEE; }
.nexo-panel .title { font-size: 20px; font-weight: 800; color: #F6EDEE; }
.nexo-panel .title .accent { color: #E53935; }
.nexo-panel .section { font-size: 13px; font-weight: 700; color: #C2A7AB; margin-top: 14px; }
.nexo-panel .value { color: #F6EDEE; font-weight: 700; }
.nexo-panel .dim { color: #C2A7AB; }
.nexo-panel button { background: rgba(229,57,53,0.18); color: #F6EDEE; border: none; border-radius: 10px; padding: 4px 12px; }
.nexo-panel button:hover { background: rgba(229,57,53,0.40); }
.nexo-panel scale trough { background: rgba(246,237,238,0.15); min-height: 6px; border-radius: 3px; }
.nexo-panel scale highlight { background: #E53935; border-radius: 3px; }
.nexo-panel switch:checked { background: #E53935; }
"""


def _layer(window: Gtk.Window, keyboard: bool) -> None:
    GtkLayerShell.init_for_window(window)
    GtkLayerShell.set_layer(window, GtkLayerShell.Layer.OVERLAY)
    GtkLayerShell.set_exclusive_zone(window, -1)
    GtkLayerShell.set_keyboard_mode(
        window, GtkLayerShell.KeyboardMode.ON_DEMAND if keyboard else GtkLayerShell.KeyboardMode.NONE)


class FpsOverlay:
    """El número de FPS del juego en la esquina superior izquierda (no recibe clics)."""

    def __init__(self, serial: str):
        self.serial = serial
        self.window = Gtk.Window()
        self.window.set_app_paintable(True)
        visual = self.window.get_screen().get_rgba_visual()
        if visual is not None:
            self.window.set_visual(visual)
        _layer(self.window, keyboard=False)
        GtkLayerShell.set_namespace(self.window, "nexoemulator-fps")
        for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.LEFT):
            GtkLayerShell.set_anchor(self.window, edge, True)
            GtkLayerShell.set_margin(self.window, edge, 12)
        self.label = Gtk.Label(label="— FPS")
        self.label.get_style_context().add_class("nexo-fps")
        self.window.add(self.label)
        self.window.connect("realize", lambda w: w.input_shape_combine_region(cairo.Region()))  # clics pasan
        self.latest: int | None = None
        self.running = False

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
            fps = meter.update(times) if times is not None else None
            self.latest = fps
            GLib.idle_add(self.label.set_text, f"{fps} FPS" if fps is not None else "— FPS")
            time.sleep(1)


class SettingsPanel:
    """Tarjeta de configuración centrada sobre Android."""

    def __init__(self, serial: str, settings: Settings, fps: FpsOverlay):
        self.android, self.settings, self.fps = Android(serial), settings, fps
        self.window = Gtk.Window()
        self.window.set_app_paintable(True)
        visual = self.window.get_screen().get_rgba_visual()
        if visual is not None:
            self.window.set_visual(visual)
        _layer(self.window, keyboard=True)
        GtkLayerShell.set_namespace(self.window, "nexoemulator-panel")
        self.window.connect("key-press-event", lambda _w, e: e.keyval == 0xff1b and self.hide())  # Esc
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.box.get_style_context().add_class("nexo-panel")
        self.box.set_size_request(420, -1)
        self.window.add(self.box)
        self._build()

    # ------------------------------------------------------------ armado
    def _row(self, title: str, widget: Gtk.Widget) -> None:
        row = Gtk.Box(spacing=12)
        label = Gtk.Label(label=title, xalign=0)
        label.get_style_context().add_class("dim")
        row.pack_start(label, True, True, 0)
        row.pack_end(widget, False, False, 0)
        self.box.pack_start(row, False, False, 0)

    def _section(self, title: str) -> None:
        label = Gtk.Label(label=title.upper(), xalign=0)
        label.get_style_context().add_class("section")
        self.box.pack_start(label, False, False, 0)

    def _value(self) -> Gtk.Label:
        label = Gtk.Label(label="…", xalign=1)
        label.get_style_context().add_class("value")
        return label

    def _build(self) -> None:
        header = Gtk.Box(spacing=8)
        title = Gtk.Label(xalign=0)
        title.set_markup('<span>Configuración de Nexo</span><span foreground="#E53935">Emulator</span>')
        title.get_style_context().add_class("title")
        header.pack_start(title, True, True, 0)
        close = Gtk.Button(label="✕")
        close.connect("clicked", lambda _b: self.hide())
        header.pack_end(close, False, False, 0)
        self.box.pack_start(header, False, False, 0)

        self._section("Rendimiento")
        self.fps_switch = Gtk.Switch(active=self.settings.show_fps)
        self.fps_switch.connect("notify::active", self._toggle_fps)
        self._row("Mostrar FPS en pantalla", self.fps_switch)
        self.fps_value, self.hz_value = self._value(), self._value()
        self._row("FPS del juego", self.fps_value)
        self._row("Frecuencia de la pantalla", self.hz_value)

        self._section("Pantalla")
        self.dpi = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 120, 400, 10)
        self.dpi.set_size_request(200, -1)
        self.dpi.set_value_pos(Gtk.PositionType.LEFT)
        self.dpi.connect("button-release-event", lambda *_: self._apply_dpi())
        self._row("Densidad (DPI): más = interfaz más grande", self.dpi)
        reset = Gtk.Button(label="Restablecer densidad")
        reset.connect("clicked", lambda _b: self._run(lambda: self.android.set_density(None), self.refresh))
        self._row("", reset)

        self._section("Sonido")
        self.volume = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 15, 1)
        self.volume.set_size_request(200, -1)
        self.volume.set_value_pos(Gtk.PositionType.LEFT)
        self.volume.connect("value-changed", lambda s: self._run(lambda: self.android.set_volume(int(s.get_value()))))
        self._row("Volumen de Android", self.volume)

        self._section("Sistema")
        self.info_values = {name: self._value() for name in ("Android", "Modelo", "Traducción ARM")}
        for name, label in self.info_values.items():
            self._row(name, label)

    # --------------------------------------------------------- acciones
    @staticmethod
    def _run(work, then=None) -> None:
        def task():
            work()
            if then:
                GLib.idle_add(then)
        threading.Thread(target=task, daemon=True).start()

    def _toggle_fps(self, switch, _param) -> None:
        self.settings.show_fps = switch.get_active()
        self.settings.save()
        self.fps.show() if self.settings.show_fps else self.fps.hide()

    def _apply_dpi(self) -> bool:
        value = int(self.dpi.get_value())
        self._run(lambda: self.android.set_density(value))
        return False

    def refresh(self) -> bool:
        """Lee de Android los valores actuales (en otro hilo) y los pone en el panel."""
        def work():
            density, volume, hz, info = (self.android.density(), self.android.volume(),
                                         self.android.refresh(), self.android.info())

            def apply():
                if density:
                    self.dpi.set_value(density[0])
                if volume:
                    self.volume.set_range(0, volume[1])
                    self.volume.set_value(volume[0])
                self.hz_value.set_text(f"{hz} Hz" if hz else "—")
                for name, value in info.items():
                    self.info_values[name].set_text(value or "—")
                return False
            GLib.idle_add(apply)
        threading.Thread(target=work, daemon=True).start()
        return False

    def _tick_fps(self) -> bool:
        if not self.window.get_visible():
            return False
        latest = self.fps.latest
        self.fps_value.set_text(f"{latest}" if latest is not None else "— (actívalo arriba)")
        return True

    # ---------------------------------------------------- mostrar/ocultar
    def toggle(self) -> None:
        self.hide() if self.window.get_visible() else self.show()

    def show(self) -> None:
        self.window.show_all()
        self.refresh()
        GLib.timeout_add(500, self._tick_fps)

    def hide(self) -> bool:
        self.window.hide()
        return True
