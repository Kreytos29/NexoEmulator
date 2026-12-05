"""
Barra lateral de NexoEmulator (como la de BlueStacks), pegada a la ventana del emulador.

Va junto al borde derecho de la ventana de Waydroid (o al izquierdo si no hay sitio, sin pisar
la barra de Caelestia) y la sigue al moverla o redimensionarla. Se muestra solo con el emulador
en ventana y en el escritorio que se está viendo; en pantalla completa desaparece. No toma el
teclado (el juego no pierde el foco).

Uso:  python3 -m nexoemulator.sidebar [--serial 192.168.240.112:5555]
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell  # noqa: E402

from nexoemulator.mapper_watch import single_instance  # noqa: E402
from nexoemulator.sidebar_logic import (  # noqa: E402
    action_command, emulator_window, panel_geometry, screenshot_path, sidebar_target,
)

WIDTH = 58
SHOTS_DIR = Path(os.environ.get("XDG_PICTURES_DIR", Path.home() / "Imágenes")) / "NexoEmulator"
FOLLOW_MS = 80  # con la barra visible, cada cuánto se mira si la ventana se movió o cambió de tamaño
REFRESH_EVENTS = (b"workspace", b"focusedmon", b"fullscreen", b"openwindow", b"closewindow",
                  b"movewindow", b"activewindow", b"monitoradded", b"monitorremoved")

# (acción, ícono, texto de respaldo, ayuda)
BUTTONS = [
    ("editor", "input-keyboard-symbolic", "⌨", "Controles del juego (editor del mapeador, F10)"),
    ("keys", "view-reveal-symbolic", "👁", "Mostrar u ocultar las teclas sobre el juego (F7)"),
    ("fullscreen", "view-fullscreen-symbolic", "⛶", "Pantalla completa"),
    (None, None, None, None),
    ("vol_up", "audio-volume-high-symbolic", "🔊", "Subir volumen de Android (Ctrl+Alt+↑)"),
    ("vol_down", "audio-volume-low-symbolic", "🔉", "Bajar volumen de Android (Ctrl+Alt+↓)"),
    (None, None, None, None),
    ("install", "document-open-symbolic", "📦", "Instalar APK / XAPK"),
    ("screenshot", "camera-photo-symbolic", "📷", f"Captura de pantalla (se guarda en {SHOTS_DIR})"),
    (None, None, None, None),
    ("back", "go-previous-symbolic", "◀", "Atrás"),
    ("home", "go-home-symbolic", "●", "Inicio"),
    ("recents", "view-app-grid-symbolic", "■", "Apps recientes"),
    ("spacer", None, None, None),
    ("close", "window-close-symbolic", "✕", "Cerrar NexoEmulator"),
]

CSS = b"""
window.nexo-sidebar { background: transparent; }
.nexo-sidebar .panel { background: linear-gradient(180deg, #0A0A0B, #1C0B0D); border: 1px solid rgba(229,57,53,0.30); }
.nexo-sidebar .panel.right { border-radius: 0 14px 14px 0; border-left: none; }
.nexo-sidebar .panel.left { border-radius: 14px 0 0 14px; border-right: none; }
.nexo-sidebar .panel.inside { border-radius: 0; }
.nexo-sidebar button { background: transparent; border: none; box-shadow: none; border-radius: 12px;
                       color: #F6EDEE; padding: 8px; margin: 2px 6px; min-width: 0; min-height: 0; }
.nexo-sidebar button:hover { background: rgba(229,57,53,0.22); }
.nexo-sidebar button:active { background: rgba(229,57,53,0.45); }
.nexo-sidebar button.close:hover { background: #E53935; }
.nexo-sidebar separator { background: rgba(246,237,238,0.12); margin: 6px 12px; min-height: 1px; }
.nexo-sidebar .logo { color: #E53935; font-weight: 800; font-size: 20px; margin: 10px 0 6px 0; }
"""


def hypr(*args: str):
    """``hyprctl -j <args>`` por el socket de Hyprland (sin lanzar procesos: se llama seguido)."""
    path = os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), "hypr",
                        os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", ""), ".socket.sock")
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)
            sock.connect(path)
            sock.sendall(("j/" + " ".join(args)).encode())
            data = b""
            while chunk := sock.recv(65536):
                data += chunk
        return json.loads(data) if data else None
    except (OSError, ValueError):
        return None


def dispatch(lua: str) -> None:
    subprocess.run(["hyprctl", "dispatch", lua], capture_output=True, timeout=2)


class Sidebar:
    def __init__(self, serial: str):
        self.serial = serial
        self.monitor_name: str | None = None
        self.placed: tuple | None = None  # (x, y, alto, lado) aplicado
        self.window = Gtk.Window()
        self.window.get_style_context().add_class("nexo-sidebar")
        self.window.set_app_paintable(True)
        visual = self.window.get_screen().get_rgba_visual()
        if visual is not None:
            self.window.set_visual(visual)  # esquinas redondeadas sobre fondo transparente
        self.window.set_size_request(WIDTH, -1)
        GtkLayerShell.init_for_window(self.window)
        GtkLayerShell.set_namespace(self.window, "nexoemulator-sidebar")
        GtkLayerShell.set_layer(self.window, GtkLayerShell.Layer.TOP)
        # Se ubica con márgenes desde la esquina superior izquierda del monitor, junto a la ventana.
        for edge in (GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.TOP):
            GtkLayerShell.set_anchor(self.window, edge, True)
        GtkLayerShell.set_exclusive_zone(self.window, -1)  # no reserva espacio ni se corre por otras barras
        GtkLayerShell.set_keyboard_mode(self.window, GtkLayerShell.KeyboardMode.NONE)
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.window.add(self._build())

    def _build(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.get_style_context().add_class("panel")
        self.panel = box
        logo = Gtk.Label(label="N")
        logo.get_style_context().add_class("logo")
        logo.set_tooltip_text("NexoEmulator")
        box.pack_start(logo, False, False, 0)
        theme = Gtk.IconTheme.get_default()
        for action, icon, fallback, tooltip in BUTTONS:
            if action is None:
                box.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)
                continue
            if action == "spacer":
                box.pack_start(Gtk.Box(), True, True, 0)
                continue
            button = Gtk.Button()
            if theme.has_icon(icon):
                button.set_image(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.LARGE_TOOLBAR))
            else:
                button.set_label(fallback)
            button.set_tooltip_text(tooltip)
            button.set_can_focus(False)
            if action == "close":
                button.get_style_context().add_class("close")
            button.connect("clicked", lambda _b, a=action: self.run(a))
            box.pack_start(button, False, False, 0)
        return box

    # ------------------------------------------------------------ acciones
    def run(self, action: str) -> None:
        command = action_command(action, self.serial)
        if command:
            subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        window = emulator_window(hypr("clients") or [])
        if window is None:
            return
        address = window["address"]
        if action == "fullscreen":
            dispatch(f'hl.dsp.focus({{ window = "address:{address}" }})')
            dispatch('hl.dsp.window.fullscreen({ mode = "fullscreen" })')
        elif action == "close":
            dispatch(f'hl.dsp.focus({{ window = "address:{address}" }})')
            dispatch("hl.dsp.window.close()")
        elif action == "screenshot":
            self._screenshot(window)

    @staticmethod
    def _screenshot(window: dict) -> None:
        (x, y), (w, h) = window["at"], window["size"]
        SHOTS_DIR.mkdir(parents=True, exist_ok=True)
        path = screenshot_path(SHOTS_DIR, datetime.now())
        ok = subprocess.run(["grim", "-g", f"{x},{y} {w}x{h}", str(path)], capture_output=True).returncode == 0
        subprocess.Popen(["notify-send", "-a", "NexoEmulator", "-i", "nexoemulator",
                          "Captura guardada" if ok else "No se pudo hacer la captura", str(path) if ok else ""])

    # --------------------------------------------------- mostrar / ocultar
    def refresh(self) -> bool:
        clients, monitors = hypr("clients") or [], hypr("monitors") or []
        target = sidebar_target(clients, monitors)
        window = emulator_window(clients)
        monitor = next((m for m in monitors if m.get("name") == target), None)
        if target is None or window is None or monitor is None:
            if self.window.get_visible():
                self.window.hide()
                self.placed = None
            return False
        if target != self.monitor_name:
            self.monitor_name = target
            self._move_to_monitor(target)
        placed = panel_geometry(window, monitor, WIDTH)
        if placed != self.placed:
            x, y, height, side = placed
            GtkLayerShell.set_margin(self.window, GtkLayerShell.Edge.LEFT, x - monitor["x"])
            GtkLayerShell.set_margin(self.window, GtkLayerShell.Edge.TOP, y - monitor["y"])
            self.window.set_size_request(WIDTH, height)
            self.window.resize(WIDTH, height)
            context = self.panel.get_style_context()
            for name in ("right", "left", "inside"):
                context.remove_class(name)
            context.add_class(side)
            self.placed = placed
        if not self.window.get_visible():
            self.window.show_all()
        return False

    def follow(self) -> bool:
        """Mientras se ve, sigue a la ventana (moverla o redimensionarla no siempre manda eventos)."""
        if self.window.get_visible():
            self.refresh()
        return True

    def _move_to_monitor(self, name: str) -> None:
        monitors = hypr("monitors") or []
        display = Gdk.Display.get_default()
        for index, monitor in enumerate(sorted(monitors, key=lambda m: m.get("id", 0))):
            if monitor.get("name") == name and index < display.get_n_monitors():
                GtkLayerShell.set_monitor(self.window, display.get_monitor(index))
                return

    def watch_hyprland(self) -> None:
        """Escucha los eventos de Hyprland (socket2) y recalcula si hay que mostrarse."""
        runtime = os.environ.get("XDG_RUNTIME_DIR", "")
        path = os.path.join(runtime, "hypr", os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", ""), ".socket2.sock")
        while True:
            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
                    sock.connect(path)
                    buffer = b""
                    while True:
                        chunk = sock.recv(4096)
                        if not chunk:
                            break
                        buffer += chunk
                        *lines, buffer = buffer.split(b"\n")
                        if any(line.startswith(REFRESH_EVENTS) for line in lines):
                            GLib.idle_add(self.refresh)
            except OSError:
                pass
            threading.Event().wait(2)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Barra lateral de NexoEmulator.")
    parser.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "192.168.240.112:5555"))
    args = parser.parse_args(argv)
    lock = single_instance(Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "nexoemulator-sidebar.lock")
    if lock is None:
        print("Barra lateral: ya hay una abierta.", flush=True)
        return 0  # dos barras reservarían el doble de espacio
    signal.signal(signal.SIGTERM, lambda *_: GLib.idle_add(Gtk.main_quit))
    signal.signal(signal.SIGINT, lambda *_: GLib.idle_add(Gtk.main_quit))
    sidebar = Sidebar(args.serial)
    threading.Thread(target=sidebar.watch_hyprland, daemon=True).start()
    GLib.timeout_add_seconds(2, lambda: (sidebar.refresh(), True)[1])  # por si se pierde un evento
    GLib.timeout_add(FOLLOW_MS, sidebar.follow)
    sidebar.refresh()
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
