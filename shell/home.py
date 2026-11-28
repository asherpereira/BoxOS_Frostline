#!/usr/bin/python3
import getpass
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkX11", "3.0")
from gi.repository import Gdk, GdkX11, Gio, GLib, Gtk

from landscape import Landscape
from launcher import AppWindows, read_catalog

PAGES = ("Home", "Discover", "Apps", "Search", "Settings")
TOOLS = {
    "Wi-Fi": ("Choose a wireless network", ["xterm", "-T", "Wi-Fi", "-e", "nmtui", "connect"]),
    "Ethernet": ("Edit wired connections", ["xterm", "-T", "Ethernet", "-e", "nmtui", "edit"]),
    "Bluetooth": ("Pair a remote or speaker", ["blueman-manager"]),
    "Display": ("Change resolution and layout", ["arandr"]),
    "Audio": ("Select HDMI or speakers", ["pavucontrol"]),
}
FEATURES = [
    ("Watch on YouTube", "YouTube", "Video, from your sofa.", "youtube"),
    ("Listen on Spotify", "Spotify", "Music and podcasts.", "spotify"),
    ("Open Stremio", "Stremio", "Your streaming library.", "stremio"),
]


def styled(widget, css):
    for name in css.split():
        widget.get_style_context().add_class(name)
    return widget


def label(text, css="", align=0):
    return styled(Gtk.Label(label=text, xalign=align), css)


def button(text, callback, css=""):
    item = styled(Gtk.Button(label=text), css)
    item.connect("clicked", lambda *_: callback())
    return item


def scroller(child, horizontal=False):
    scroll = Gtk.ScrolledWindow()
    auto, never = Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER
    scroll.set_policy(auto if horizontal else never, never if horizontal else auto)
    scroll.add(child)
    return scroll


def custom_apps(path):
    try:
        entries = json.loads(path.read_text())
    except (OSError, ValueError):
        return []
    if not isinstance(entries, list):
        return []
    apps = []
    for entry in entries[:15]:
        if not isinstance(entry, dict):
            continue
        name, url = entry.get("name"), entry.get("url")
        if isinstance(name, str) and name.strip() and valid_url(url):
            apps.append(dict(id=f"slot{len(apps)+6}", name=name[:35], url=url, category="Web app", color="#315665"))
    return apps


def valid_url(url):
    if not isinstance(url, str) or len(url) > 2048 or re.search(r"[\s\x00-\x1f]", url):
        return False
    try:
        parsed = urlparse(url)
        return parsed.scheme == "https" and bool(parsed.hostname) and parsed.username is None
    except ValueError:
        return False


class Frostline(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.boxos.Frostline", flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.window = None
        self.launcher = AppWindows()
        self.builtins = read_catalog()
        self.settings_path = Path(GLib.get_user_config_dir()) / "boxos-frostline/apps.json"
        self.apps = self.builtins + custom_apps(self.settings_path)
        self.page = "Home"
        self.dialog = None
        self.nav = {}
        self.feature = 0

    def do_activate(self):
        if self.window is None:
            self.build_window()
        if self.dialog:
            self.dialog.response(Gtk.ResponseType.CANCEL)
        self.show_page("Home")
        self.window.show_all()
        self.window.present_with_time(GdkX11.x11_get_server_time(self.window.get_window()))

    def build_window(self):
        self.window = Gtk.ApplicationWindow(application=self, title="boxOS Frostline")
        self.window.set_default_size(1280, 720)
        self.window.connect("key-press-event", self.on_key)
        self.window.connect("delete-event", lambda *_: True)
        css = Gtk.CssProvider()
        css.load_from_path(str(Path(__file__).with_name("style.css")))
        colors = Gtk.CssProvider()
        rules = "".join(f".tile-{a['id']} {{ background-color: {a['color']}; }}" for a in self.builtins)
        colors.load_from_data((rules + ".tile-custom { background-color: #315665; }").encode())
        for provider in (css, colors):
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                                   Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        frame.set_border_width(24)
        self.window.add(frame)
        header = Gtk.Box(spacing=4)
        header.pack_start(label("boxOS", "brand"), False, False, 12)
        for page in PAGES:
            self.nav[page] = button(page, lambda p=page: self.show_page(p), "nav")
            header.pack_start(self.nav[page], False, False, 0)
        self.clock = label("", "clock", 1)
        header.pack_start(self.clock, True, True, 8)
        header.pack_start(button("☰", self.quick_panel, "nav"), False, False, 0)
        avatar = label(getpass.getuser()[0].upper(), "avatar", .5)
        avatar.set_tooltip_text(getpass.getuser())
        header.pack_end(avatar, False, False, 0)
        frame.pack_start(header, False, False, 0)
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        frame.pack_start(self.body, True, True, 0)
        frame.pack_end(label("Arrows   Navigate       Enter   Select       Esc   Back       F1   Home       F2   Quick settings", "dim"),
                       False, False, 0)
        self.update_clock()
        GLib.timeout_add_seconds(1, self.update_clock)
        if not os.environ.get("FROSTLINE_WINDOWED"):
            self.window.fullscreen()

    def update_clock(self):
        self.clock.set_text(datetime.now().strftime("%H:%M"))
        return True

    def on_key(self, window, event):
        key = Gdk.keyval_name(event.keyval)
        if key in ("F1", "XF86HomePage", "Escape", "XF86Back"):
            self.show_page("Home")
            return True
        if key in ("F2", "Menu"):
            self.quick_panel()
            return True
        directions = {"Up": Gtk.DirectionType.UP, "Down": Gtk.DirectionType.DOWN,
                      "Left": Gtk.DirectionType.LEFT, "Right": Gtk.DirectionType.RIGHT}
        if key in directions:
            if isinstance(window.get_focus(), Gtk.Entry) and key in ("Left", "Right"):
                return False
            return window.child_focus(directions[key])
        return False

    def show_page(self, name):
        self.page = name
        for key, nav in self.nav.items():
            ctx = nav.get_style_context()
            if key == name:
                ctx.add_class("current")
            else:
                ctx.remove_class("current")
        for child in self.body.get_children():
            child.destroy()
        if name == "Home":
            first = self.home()
        elif name == "Discover":
            first = self.discover()
        elif name == "Apps":
            self.body.pack_start(label("Your apps", "heading"), False, False, 0)
            grid = self.grid(self.apps, include_add=True)
            self.body.pack_start(scroller(grid), True, True, 0)
            first = grid.get_child_at(0, 0)
        elif name == "Search":
            first = self.search()
        else:
            self.body.pack_start(label("Settings", "heading"), False, False, 0)
            grid = self.settings_grid()
            self.body.pack_start(scroller(grid), True, True, 0)
            first = grid.get_child_at(0, 0)
        self.body.show_all()
        # On pages reached via the nav, retain the selected tab for adjacent
        # navigation. Home and Search have an immediately useful primary action.
        target = first if name in ("Home", "Search") else self.nav[name]
        if target:
            target.grab_focus()

    def home(self):
        feature = FEATURES[self.feature]
        hero = Gtk.Overlay()
        hero.add(Landscape())
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        content.set_halign(Gtk.Align.START)
        content.set_valign(Gtk.Align.CENTER)
        content.set_margin_start(36)
        content.pack_start(label("F R O S T L I N E", "eyebrow"), False, False, 0)
        content.pack_start(label(feature[1], "hero-title"), False, False, 0)
        content.pack_start(label(feature[2], "hero-note"), False, False, 0)
        actions = Gtk.Box(spacing=8)
        actions.set_margin_top(12)
        app = next(a for a in self.apps if a["id"] == feature[3])
        primary = button(feature[0], lambda: self.launch(app), "primary")
        actions.add(primary)
        actions.add(button("Next", self.next_feature))
        content.add(actions)
        hero.add_overlay(content)
        hero.set_size_request(-1, 190)
        self.body.pack_start(hero, True, True, 0)
        self.body.pack_start(label("Your apps", "heading"), False, False, 0)
        dock = Gtk.Box(spacing=10)
        for app in self.apps:
            dock.add(self.tile(app))
        scroll = scroller(dock, horizontal=True)
        scroll.set_min_content_height(116)
        self.body.pack_start(scroll, False, False, 0)
        return primary

    def next_feature(self):
        self.feature = (self.feature + 1) % len(FEATURES)
        self.show_page("Home")

    def tile(self, app):
        color = app["id"] if app in self.builtins else "custom"
        item = styled(Gtk.Button(), f"tile tile-{color}")
        item.set_size_request(174, 98)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        text.add(label(app["name"], "tile-name"))
        text.add(label(app["category"], "tile-type"))
        item.add(text)
        item.get_accessible().set_name(app["name"])
        item.connect("clicked", lambda *_: self.launch(app))
        return item

    def grid(self, apps, include_add=False):
        grid = Gtk.Grid(column_spacing=10, row_spacing=10, column_homogeneous=True)
        tiles = [self.tile(app) for app in apps]
        if include_add and len(self.apps) < 20:
            tiles.append(button("+ Add web app", self.add_app))
        for i, tile in enumerate(tiles):
            grid.attach(tile, i % 3, i // 3, 1, 1)
        return grid

    def discover(self):
        self.body.add(label("Discover", "heading"))
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for category in ("Film & TV", "Video", "Music"):
            content.add(label(category, "eyebrow"))
            content.add(self.grid([a for a in self.apps if a["category"] == category]))
        self.body.pack_start(scroller(content), True, True, 0)
        return self.nav["Discover"]

    def search(self):
        self.body.add(label("Search your apps", "heading"))
        entry = Gtk.SearchEntry()
        entry.set_placeholder_text("App name or category")
        self.body.add(entry)
        results = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.body.pack_start(scroller(results), True, True, 0)

        def refresh(*_):
            for child in results.get_children():
                child.destroy()
            q = entry.get_text().strip().casefold()
            matches = [a for a in self.apps if q in (a["name"] + " " + a["category"]).casefold()]
            results.add(self.grid(matches) if matches else label("No matching apps.", "dim"))
            results.show_all()

        entry.connect("search-changed", refresh)
        refresh()
        return entry

    def launch(self, app):
        try:
            self.launcher.activate(app)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            self.notice(str(exc))

    def notice(self, message):
        dlg = Gtk.MessageDialog(transient_for=self.dialog or self.window, modal=True,
                                message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.CLOSE,
                                text=message)
        dlg.run()
        dlg.destroy()

    def run_tool(self, command):
        try:
            subprocess.Popen(command, start_new_session=True)
        except OSError as exc:
            self.notice(str(exc))

    def settings_grid(self):
        grid = Gtk.Grid(row_spacing=10, column_spacing=10, column_homogeneous=True)
        for i, (name, (detail, cmd)) in enumerate(TOOLS.items()):
            tile = button(name + "\n" + detail, lambda c=cmd: self.open_tool(c))
            grid.attach(tile, i % 2, i // 2, 1, 1)
        grid.attach(button("Power\nRestart or shut down", self.power), 1, 2, 1, 1)
        return grid

    def open_tool(self, cmd):
        if self.dialog:
            self.dialog.response(Gtk.ResponseType.CLOSE)
        self.run_tool(cmd)

    def quick_panel(self):
        dlg = Gtk.Dialog(title="Quick settings", transient_for=self.window, modal=True)
        self.dialog = dlg
        content = dlg.get_content_area()
        content.set_border_width(18)
        content.set_spacing(12)
        content.add(label("Quick settings", "heading"))
        grid = self.settings_grid()
        content.pack_start(scroller(grid), True, True, 0)
        dlg.set_default_size(640, 380)
        dlg.add_button("Full settings", Gtk.ResponseType.APPLY)
        dlg.add_button("Back", Gtk.ResponseType.CLOSE)
        dlg.show_all()
        grid.get_child_at(0, 0).grab_focus()
        response = dlg.run()
        dlg.destroy()
        self.dialog = None
        if response == Gtk.ResponseType.APPLY:
            self.show_page("Settings")

    def power(self):
        dlg = Gtk.Dialog(title="Power", transient_for=self.dialog or self.window, modal=True)
        dlg.get_content_area().set_border_width(18)
        dlg.get_content_area().add(label("Power options", "heading"))
        dlg.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dlg.add_button("Restart", 1)
        dlg.add_button("Shut down", 2)
        dlg.set_default_response(Gtk.ResponseType.CANCEL)
        dlg.show_all()
        result = dlg.run()
        dlg.destroy()
        if result in (1, 2):
            self.run_tool(["systemctl", "reboot" if result == 1 else "poweroff"])

    def add_app(self):
        dlg = Gtk.Dialog(title="Add web app", transient_for=self.window, modal=True)
        box = dlg.get_content_area()
        box.set_border_width(16)
        box.set_spacing(6)
        name, url = Gtk.Entry(), Gtk.Entry()
        name.set_max_length(35)
        for title, field in (("App name", name), ("HTTPS address", url)):
            box.add(label(title))
            box.add(field)
        dlg.add_button("Cancel", Gtk.ResponseType.CANCEL)
        save = dlg.add_button("Save", Gtk.ResponseType.OK)

        def validate(*_):
            save.set_sensitive(bool(name.get_text().strip()) and valid_url(url.get_text().strip()))

        for field in (name, url):
            field.connect("changed", validate)
        validate()
        dlg.show_all()
        success = dlg.run() == Gtk.ResponseType.OK
        new = {"name": name.get_text().strip(), "url": url.get_text().strip()}
        dlg.destroy()
        if success:
            path = self.settings_path
            entries = [{"name": a["name"], "url": a["url"]} for a in custom_apps(path)]
            if len(entries) >= 15:
                self.notice("All 20 app slots are in use.")
                return
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps(entries + [new], indent=2))
                tmp.replace(path)
            except OSError as exc:
                self.notice(str(exc))
                return
            self.apps = self.builtins + custom_apps(path)
            self.show_page("Apps")

    def do_shutdown(self):
        self.launcher.close_all()
        Gtk.Application.do_shutdown(self)


if __name__ == "__main__":
    sys.exit(Frostline().run(sys.argv))
