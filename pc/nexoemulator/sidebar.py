"""
Barra lateral de NexoEmulator (como la de BlueStacks), pegada a la ventana del emulador.

Es una VENTANA normal (flotante, sin bordes; clase ``nexoemulator-sidebar``), no una capa del
escritorio: así queda en el orden normal de las ventanas y las notificaciones, el vídeo flotante
y las demás ventanas pueden ir por encima. Se coloca junto al borde derecho de la ventana de
Waydroid (o al izquierdo si no hay sitio, sin pisar la barra de Caelestia), la sigue al moverla
o redimensionarla y sube con ella cuando el emulador pasa al frente. Se oculta en pantalla
completa y sin emulador. Las reglas de Hyprland (sin borde, sin foco) están en hypr-user.lua.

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
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from nexoemulator.mapper_watch import single_instance  # noqa: E402
from nexoemulator.sidebar_logic import (  # noqa: E402
    action_command, emulator_window, panel_geometry, screenshot_path, sidebar_target,
)

APP_ID = "nexoemulator-sidebar"  # clase de la ventana en Hyprland (ver reglas en hypr-user.lua)
WIDTH = 58
SHOTS_DIR = Path(os.environ.get("XDG_PICTURES_DIR", Path.home() / "Imágenes")) / "NexoEmulator"
FOLLOW_MS = 80  # con la barra visible, cada cuánto se mira si la ventana se movió o cambió de tamaño
REFRESH_EVENTS = (b"workspace", b"focusedmon", b"fullscreen", b"openwindow", b"closewindow",
                  b"movewindow", b"activewindow", b"monitoradded", b"monitorremoved", b"changefloatingmode")

# (acción, ícono, texto de respaldo, ayuda)
BUTTONS = [
    ("settings", "emblem-system-symbolic", "⚙", "Configuración: FPS, pantalla, sonido, sistema"),
    (None, None, None, None),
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
window.nexo-sidebar { background: linear-gradient(180deg, #0A0A0B, #1C0B0D); }
.nexo-sidebar button { background: transparent; border: none; box-shadow: none; border-radius: 12px;
                       color: #F6EDEE; padding: 7px; margin: 2px 5px; min-width: 0; min-height: 0; }
.nexo-sidebar button:hover { background: rgba(229,57,53,0.22); }
.nexo-sidebar button:active { background: rgba(229,57,53,0.45); }
.nexo-sidebar button.close:hover { background: #E53935; }
.nexo-sidebar separator { background: rgba(246,237,238,0.12); margin: 6px 10px; min-height: 1px; }
.nexo-sidebar .logo { color: #E53935; font-weight: 800; font-size: 20px; margin: 10px 0 6px 0; }
"""


# --------------------------------------------------------------- Hyprland
# Incrustada en la ventana del emulador, la barra corre dentro del Hyprland anidado, pero sus
# botones (pantalla completa, cerrar, captura) actúan sobre esa ventana en el escritorio de fuera.
HOST_SIGNATURE = os.environ.get("NEXO_HOST_HYPRLAND") or os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")
OUTER_PID = int(os.environ.get("NEXO_OUTER_PID", "0") or 0)


def _socket_path() -> str:
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), "hypr", HOST_SIGNATURE, ".socket.sock")


def _ipc(command: str) -> bytes | None:
    """Una orden por el socket del Hyprland del escritorio (sin lanzar procesos: se llama seguido)."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)
            sock.connect(_socket_path())
            sock.sendall(command.encode())
            data = b""
            while chunk := sock.recv(65536):
                data += chunk
        return data
    except OSError:
        return None


def hypr(*args: str):
    data = _ipc("j/" + " ".join(args))
    try:
        return json.loads(data) if data else None
    except ValueError:
        return None


def dispatch(lua: str) -> None:
    _ipc("dispatch " + lua)


def run_on_desktop(command: str) -> None:
    """Lanza ``command`` en el escritorio de fuera (no dentro de la ventana del emulador)."""
    dispatch('hl.dsp.exec_cmd("' + command.replace("\\", "\\\\").replace('"', '\\"') + '")')


def outer_window(clients: list[dict]) -> dict | None:
    """La ventana de NexoEmulator en el escritorio: la integrada (por pid) o la de Waydroid."""
    if OUTER_PID:
        return next((c for c in clients if c.get("pid") == OUTER_PID), None)
    return emulator_window(clients)


def own_window(clients: list[dict]) -> dict | None:
    return next((c for c in clients if c.get("class") == APP_ID), None)


# ----------------------------------------------------------------- barra
class Sidebar:
    def __init__(self, serial: str):
        self.serial = serial
        self.placed: tuple | None = None  # (x, y, alto) aplicado
        self.settings_panel = None  # panel de configuración (solo dentro de la ventana integrada)
        self.window = Gtk.Window(title="NexoEmulator — barra")
        self.window.get_style_context().add_class("nexo-sidebar")
        self.window.set_decorated(False)
        self.window.set_skip_taskbar_hint(True)
        self.window.set_accept_focus(False)
        self.window.set_default_size(WIDTH, 600)
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.window.add(self._build())

    def _build(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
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
        if action == "settings":
            if self.settings_panel is not None:
                self.settings_panel.toggle()
            return
        command = action_command(action, self.serial)
        if command and action == "install" and OUTER_PID:
            # El selector de archivos va en el escritorio, no dentro de la ventana del emulador.
            run_on_desktop(" ".join(command))
            return
        if command:
            subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        window = outer_window(hypr("clients") or [])
        if window is None:
            return
        address = window["address"]
        if action == "fullscreen":
            dispatch(f'hl.dsp.window.fullscreen({{ mode = "fullscreen", window = "address:{address}" }})')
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

    # --------------------------------------------- mostrar / colocar / subir
    def refresh(self, raise_with_emulator: bool = False) -> bool:
        clients, monitors = hypr("clients") or [], hypr("monitors") or []
        target = sidebar_target(clients, monitors)
        emulator = emulator_window(clients)
        monitor = next((m for m in monitors if m.get("name") == target), None)
        if target is None or emulator is None or monitor is None:
            if self.window.get_visible():
                self.window.hide()
                self.placed = None
            return False
        if not self.window.get_visible():
            self.window.show_all()
            return False  # la ventana aparece en el próximo paso; ahí se coloca
        me = own_window(clients)
        if me is None:
            return False
        address = me["address"]
        if (me.get("workspace") or {}).get("id") != (emulator.get("workspace") or {}).get("id"):
            dispatch(f'hl.dsp.window.move({{ window = "address:{address}", '
                     f'workspace = "{emulator["workspace"]["id"]}", follow = false }})')
        x, y, height, _side = panel_geometry(emulator, monitor, WIDTH)
        if (x, y, height) != (me["at"][0], me["at"][1], me["size"][1]) or self.placed != (x, y, height):
            dispatch(f'hl.dsp.window.resize({{ x = {WIDTH}, y = {height}, window = "address:{address}" }})')
            dispatch(f'hl.dsp.window.move({{ x = {x}, y = {y}, relative = false, window = "address:{address}" }})')
            self.placed = (x, y, height)
        if raise_with_emulator:
            dispatch(f'hl.dsp.window.alter_zorder({{ mode = "top", window = "address:{address}" }})')
        return False

    def follow(self) -> bool:
        """Mientras se ve, sigue a la ventana (moverla o redimensionarla no siempre manda eventos)."""
        if self.window.get_visible():
            self.refresh()
        return True

    def watch_hyprland(self) -> None:
        """Escucha los eventos de Hyprland (socket2): recolocar y subir junto con el emulador."""
        path = _socket_path().replace(".socket.sock", ".socket2.sock")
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
                        # El emulador pasó al frente: la barra sube con él.
                        raised = any(line.lower().startswith(b"activewindow>>waydroid") for line in lines)
                        if raised or any(line.startswith(REFRESH_EVENTS) for line in lines):
                            GLib.idle_add(self.refresh, raised)
            except OSError:
                pass
            threading.Event().wait(2)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Barra lateral de NexoEmulator.")
    parser.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "192.168.240.112:5555"))
    parser.add_argument("--embedded", action="store_true",
                        help="dentro de la ventana del emulador (compositor anidado): solo mostrarse")
    args = parser.parse_args(argv)
    lock = single_instance(Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "nexoemulator-sidebar.lock")
    if lock is None:
        print("Barra lateral: ya hay una abierta.", flush=True)
        return 0  # dos barras se pelearían por el mismo lugar
    GLib.set_prgname(APP_ID)  # en Wayland es la clase de la ventana (las reglas de Hyprland la usan)
    signal.signal(signal.SIGTERM, lambda *_: GLib.idle_add(Gtk.main_quit))
    signal.signal(signal.SIGINT, lambda *_: GLib.idle_add(Gtk.main_quit))
    sidebar = Sidebar(args.serial)
    if args.embedded:
        # Dentro de la ventana del emulador (Hyprland anidado): acoplada a la derecha y reservando
        # su ancho (layer-shell con zona exclusiva), así Android ocupa el resto de la ventana.
        gi.require_version("GtkLayerShell", "0.1")
        from gi.repository import GtkLayerShell  # noqa: PLC0415
        GtkLayerShell.init_for_window(sidebar.window)
        GtkLayerShell.set_namespace(sidebar.window, APP_ID)
        GtkLayerShell.set_layer(sidebar.window, GtkLayerShell.Layer.TOP)
        for edge in (GtkLayerShell.Edge.RIGHT, GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM):
            GtkLayerShell.set_anchor(sidebar.window, edge, True)
        sidebar.window.get_child().set_size_request(WIDTH, -1)  # ancho exacto: sin hueco con Android
        GtkLayerShell.set_exclusive_zone(sidebar.window, WIDTH)
        GtkLayerShell.set_keyboard_mode(sidebar.window, GtkLayerShell.KeyboardMode.NONE)
        sidebar.window.show_all()

        # Contador de FPS y panel de configuración, sobre Android dentro de la misma ventana.
        from nexoemulator.panel import PANEL_CSS, FpsOverlay, SettingsPanel  # noqa: PLC0415
        from nexoemulator.settings import Settings  # noqa: PLC0415
        css = Gtk.CssProvider()
        css.load_from_data(PANEL_CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        settings = Settings.load()
        fps = FpsOverlay(args.serial, settings.fps_position)
        sidebar.settings_panel = SettingsPanel(args.serial, settings, fps)
        if settings.show_fps:
            fps.show()

        def follow_fullscreen() -> bool:
            # Como BlueStacks: en pantalla completa la barra se esconde (y Android usa todo el ancho).
            outer = outer_window(hypr("clients") or [])
            fullscreen = bool(outer and outer.get("fullscreen"))
            if fullscreen and sidebar.window.get_visible():
                sidebar.window.hide()
            elif not fullscreen and not sidebar.window.get_visible():
                sidebar.window.show_all()
            return True

        GLib.timeout_add(400, follow_fullscreen)
        Gtk.main()
        return 0
    threading.Thread(target=sidebar.watch_hyprland, daemon=True).start()
    GLib.timeout_add_seconds(2, lambda: (sidebar.refresh(), True)[1])  # por si se pierde un evento
    GLib.timeout_add(FOLLOW_MS, sidebar.follow)
    sidebar.refresh()
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
