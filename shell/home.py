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
from gi.repository import Gdk, GdkX11, Gio, GLib, Gtk, Pango

from landscape import Landscape
from launcher import AppWindows, read_catalog

TOOLS = {
    "Wi-Fi": ("Choose a wireless network", ["xterm", "-T", "Wi-Fi", "-e", "nmtui", "connect"]),
    "Ethernet": ("Edit wired connections", ["xterm", "-T", "Ethernet", "-e", "nmtui", "edit"]),
    "Bluetooth": ("Pair a remote or speaker", ["blueman-manager"]),
    "Display": ("Change resolution and layout", ["arandr"]),
    "Audio": ("Select HDMI or speakers", ["pavucontrol"]),
}
FEATURES = [
    ("Watch on YouTube", "YouTube", "Your channels, subscriptions and live streams.", "youtube", "alpine.jpg"),
    ("Listen on Spotify", "Spotify", "Play your favorite albums, playlists and podcasts.", "spotify", "stage.jpg"),
    ("Open Stremio", "Stremio", "Explore your film and TV library.", "stremio", "orbit.jpg"),
]
CATEGORIES = (("Film & TV", "video-display-symbolic"), ("Video", "media-playback-start-symbolic"),
              ("Music", "audio-x-generic-symbolic"))
GUTTER = 48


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


def icon_button(icon, name, callback, css):
    item = styled(Gtk.Button(), css)
    item.add(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.LARGE_TOOLBAR))
    item.set_tooltip_text(name)
    item.get_accessible().set_name(name)
    item.connect("clicked", lambda *_: callback())
    return item


def inset(widget, amount=GUTTER):
    widget.set_margin_start(amount)
    widget.set_margin_end(amount)
    return widget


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
        self.window.set_focus_visible(True)
        self.window.present_with_time(GdkX11.x11_get_server_time(self.window.get_window()))

    def build_window(self):
        self.window = Gtk.ApplicationWindow(application=self, title="boxOS Frostline")
        self.window.set_default_size(1280, 720)
        self.window.connect("size-allocate", self.size_changed)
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
        frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.window.add(frame)
        header = inset(Gtk.Box(spacing=8))
        header.set_margin_top(12)
        header.set_margin_bottom(12)
        brand = label("Frostline", "brand")
        brand.set_margin_end(24)
        header.pack_start(brand, False, False, 0)
        for page in ("Home", "Discover", "Apps"):
            self.nav[page] = button(page, lambda p=page: self.show_page(p), "nav")
            header.pack_start(self.nav[page], False, False, 0)
        header.pack_start(Gtk.Box(), True, True, 0)
        for page, icon in (("Search", "system-search-symbolic"), ("Settings", "preferences-system-symbolic")):
            self.nav[page] = icon_button(icon, page, lambda p=page: self.show_page(p), "nav round")
            header.pack_start(self.nav[page], False, False, 0)
        self.clock = label("", "clock", 1)
        header.pack_start(self.clock, False, False, 10)
        avatar = button(getpass.getuser()[0].upper(), self.quick_panel, "avatar round")
        avatar.set_tooltip_text("Quick settings")
        avatar.get_accessible().set_name("Quick settings")
        header.pack_end(avatar, False, False, 0)
        frame.pack_start(header, False, False, 0)
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        frame.pack_start(self.body, True, True, 0)
        self.update_clock()
        GLib.timeout_add_seconds(1, self.update_clock)
        if not os.environ.get("FROSTLINE_WINDOWED"):
            self.window.fullscreen()

    def size_changed(self, window, allocation):
        style = window.get_style_context()
        if allocation.width >= 1600 and allocation.height >= 900:
            style.add_class("large-tv")
        else:
            style.remove_class("large-tv")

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
            window.set_focus_visible(True)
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
        inset(self.body, 0 if name == "Home" else GUTTER)
        self.body.set_spacing(0 if name == "Home" else 12)
        self.body.set_margin_bottom(20)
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
        return first

    def home(self):
        action, title, detail, app_id, scene = FEATURES[self.feature]
        hero = Gtk.Overlay()
        hero.add(Landscape(scene))
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        content.set_halign(Gtk.Align.START)
        content.set_valign(Gtk.Align.CENTER)
        content.set_margin_start(GUTTER)
        content.pack_start(label("FEATURED APP", "eyebrow"), False, False, 0)
        content.pack_start(label(title, "hero-title"), False, False, 0)
        content.pack_start(label(detail, "hero-note"), False, False, 0)
        actions = Gtk.Box(spacing=8)
        actions.set_margin_top(16)
        app = next(a for a in self.builtins if a["id"] == app_id)
        primary = button(action, lambda: self.launch(app), "primary")
        actions.add(primary)
        actions.add(icon_button("go-next-symbolic", "Next featured app", self.next_feature, "next round"))
        content.add(actions)
        hero.add_overlay(content)
        dots = Gtk.Box(spacing=6)
        dots.set_valign(Gtk.Align.END)
        dots.set_halign(Gtk.Align.END)
        dots.set_margin_end(GUTTER)
        dots.set_margin_bottom(20)
        for i in range(len(FEATURES)):
            dots.add(styled(Gtk.Box(), "dot selected" if i == self.feature else "dot"))
        hero.add_overlay(dots)
        hero.set_overlay_pass_through(dots, True)
        hero.set_size_request(-1, 215)
        self.body.pack_start(hero, True, True, 0)

        self.body.pack_start(inset(label("Your apps", "heading")), False, False, 0)
        dock = Gtk.Box(spacing=12, homogeneous=True)
        for app in self.apps:
            dock.add(self.tile(app, compact=True))
        scroll = inset(scroller(dock, horizontal=True))
        scroll.set_margin_top(8)
        scroll.set_min_content_height(94)
        self.body.pack_start(scroll, False, False, 0)

        browse = inset(label("Browse by category", "heading"))
        browse.set_margin_top(12)
        browse.set_margin_bottom(8)
        self.body.pack_start(browse, False, False, 0)
        row = inset(Gtk.Box(spacing=12, homogeneous=True))
        for i, (category, icon) in enumerate(CATEGORIES):
            item = styled(Gtk.Button(), f"category category-{i}")
            inner = Gtk.Box(spacing=12)
            inner.add(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.LARGE_TOOLBAR))
            inner.pack_start(label(category), True, True, 0)
            inner.add(Gtk.Image.new_from_icon_name("go-next-symbolic", Gtk.IconSize.MENU))
            item.add(inner)
            item.get_accessible().set_name(category)
            item.connect("clicked", lambda _, c=category: self.open_category(c))
            row.pack_start(item, True, True, 0)
        self.body.pack_start(row, False, False, 0)
        return primary

    def open_category(self, category):
        entry = self.show_page("Search")
        entry.set_text(category)

    def next_feature(self):
        self.feature = (self.feature + 1) % len(FEATURES)
        self.show_page("Home")

    def tile(self, app, compact=False):
        color = app["id"] if app in self.builtins else "custom"
        item = styled(Gtk.Button(), f"tile tile-{color}")
        item.set_size_request(174, 98)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        text.set_valign(Gtk.Align.CENTER)
        name = label(app["name"], "tile-name", .5)
        name.set_ellipsize(Pango.EllipsizeMode.END)
        name.set_max_width_chars(16)
        text.add(name)
        if compact:
            styled(item, "home-tile")
            item.set_size_request(174, 80)
        else:
            text.add(label(app["category"], "tile-type", .5))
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
        for category, _ in CATEGORIES:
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
