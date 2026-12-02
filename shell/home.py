#!/usr/bin/python3
import json
import os
import re
import subprocess
import threading
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkX11", "3.0")
from gi.repository import Gdk, GdkX11, Gio, GLib, Gtk, Pango, GdkPixbuf

from profiles import Profiles
from store import AppStore, catalog
from landscape import Landscape
from launcher import AppWindows, read_catalog

TOOLS = {
    "Wi-Fi": ("Choose a wireless network", ["xterm", "-T", "Wi-Fi", "-e", "nmtui", "connect"]),
    "Ethernet": ("Edit wired connections", ["xterm", "-T", "Ethernet", "-e", "nmtui", "edit"]),
    "Bluetooth": ("Pair a remote or speaker", ["blueman-manager"]),
    "Display": ("Change resolution and layout", ["arandr"]),
    "Audio": ("Select HDMI or speakers", ["pavucontrol"]),
}
TOOL_ICONS = {"Wi-Fi": "network-wireless-symbolic", "Ethernet": "network-wired-symbolic", "Bluetooth": "bluetooth-symbolic", "Audio": "audio-volume-high-symbolic", "Display": "video-display-symbolic"}
FEATURES = [
    ("Spring", "A shepherd and her dog wake an ancient forest.", "Blender Studio   ·   2019   ·   8 min", "spring.jpg", "WhWc3b3KhnY"),
    ("Big Buck Bunny", "A gentle giant has had enough of the forest bullies.", "Blender Foundation   ·   2008   ·   10 min", "bunny.jpg", "YE7VzlLtp-4"),
]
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
        super().__init__(application_id="org.boxos.Frostline", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.add_main_option("quick", 0, GLib.OptionFlags.NONE, GLib.OptionArg.NONE, "Open quick settings", None)
        self.window = self.dialog = self.drawer = None
        self.profiles = Profiles(Path(GLib.get_user_config_dir()) / "boxos-frostline")
        self.launcher = AppWindows(self.profiles.active)
        self.builtins = read_catalog()
        self.marks = {}
        self.nav, self.feature = {}, 0
        self.page, self.update_info, self.update_message = "Home", None, ""
        self.checking = self.installing = self.store_busy = False
        self.restart_needed = False
        info = subprocess.run(["dpkg-query", "-W", "-f=${Version}", "boxos-frostline"], capture_output=True, text=True)
        self.local_version = info.stdout.strip() if info.returncode == 0 else "0.2.0"
        self.catalog = None
        self.store_message = ""
        self.load_library()

    def load_library(self):
        self.settings_path = self.profiles.apps_path
        folder = Path(GLib.get_user_data_dir()) / "boxos-frostline" / self.profiles.active / "apps"
        self.store = AppStore(folder)
        self.natives = self.store.installed()
        self.apps = self.builtins + custom_apps(self.settings_path) + [
            dict(id=a["id"], name=a["name"], category="On this device", icon=a["icon"])
            for a in self.natives.values()]

    def do_command_line(self, line):
        quick = line.get_options_dict().contains("quick")
        if quick and self.window is None:
            self.activate()
        if quick:
            self.window.present()
            self.quick_panel()
        else:
            self.activate()
        return 0

    def do_activate(self):
        if self.window is None:
            self.build_window()
        self.close_drawer()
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
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css,
                                                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.overlay = Gtk.Overlay()
        self.window.add(self.overlay)
        self.frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.overlay.add(self.frame)
        header = inset(Gtk.Box(spacing=8))
        header.set_margin_top(16)
        header.set_margin_bottom(16)
        wordmark = label("Frostline", "brand")
        wordmark.set_margin_end(24)
        header.pack_start(wordmark, False, False, 0)
        for page in ("Home", "Discover", "Apps"):
            self.nav[page] = button(page, lambda p=page: self.show_page(p), "nav")
            header.pack_start(self.nav[page], False, False, 0)
        header.pack_start(Gtk.Box(), True, True, 0)
        self.nav["Search"] = icon_button("system-search-symbolic", "Search", lambda: self.show_page("Search"), "round nav")
        header.pack_start(self.nav["Search"], False, False, 0)
        self.quick_button = icon_button("preferences-system-symbolic", "Quick settings", self.quick_panel, "round nav")
        header.pack_start(self.quick_button, False, False, 0)
        self.clock = label("", "clock", 1)
        header.pack_start(self.clock, False, False, 9)
        self.avatar = button(self.profiles.names[self.profiles.active][0].upper(), lambda: self.show_page("Profiles"), "avatar round")
        self.avatar.get_accessible().set_name("Household profiles")
        header.pack_end(self.avatar, False, False, 0)
        self.frame.pack_start(header, False, False, 0)
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.frame.pack_start(self.body, True, True, 0)
        self.update_clock()
        GLib.timeout_add_seconds(15, self.update_clock)
        if not os.environ.get("FROSTLINE_WINDOWED"):
            self.window.fullscreen()

    def size_changed(self, window, allocation):
        style = window.get_style_context()
        (style.add_class if allocation.width >= 1600 and allocation.height >= 900 else style.remove_class)("large-tv")

    def update_clock(self):
        self.clock.set_text(datetime.now().strftime("%H:%M"))
        return True

    def on_key(self, window, event):
        key = Gdk.keyval_name(event.keyval)
        if key in ("F2", "Menu", "XF86MenuKB"):
            self.quick_panel()
            return True
        if key in ("Escape", "XF86Back", "BackSpace") and not (key == "BackSpace" and isinstance(window.get_focus(), Gtk.Entry)):
            if self.drawer:
                self.close_drawer()
            else:
                self.show_page({"Updates": "Settings", "Profiles": "Settings", "Store": "Apps"}.get(self.page, "Home"))
            return True
        if key in ("F1", "XF86HomePage"):
            self.show_page("Home")
            return True
        directions = {"Up": Gtk.DirectionType.UP, "Down": Gtk.DirectionType.DOWN,
                      "Left": Gtk.DirectionType.LEFT, "Right": Gtk.DirectionType.RIGHT}
        if key in directions:
            if isinstance(window.get_focus(), Gtk.Entry) and key in ("Left", "Right"):
                return False
            window.set_focus_visible(True)
            if self.drawer:
                self.drawer.child_focus(directions[key])
                return True
            return window.child_focus(directions[key])
        if key in ("KP_Enter", "XF86Select", "Select") and isinstance(window.get_focus(), Gtk.Button):
            window.get_focus().clicked()
            return True
        return False

    def show_page(self, name):
        self.close_drawer()
        self.page = name
        for key, nav in self.nav.items():
            ctx = nav.get_style_context()
            (ctx.add_class if key == ("Apps" if name == "Store" else name) else ctx.remove_class)("current")
        for child in self.body.get_children():
            child.destroy()
        inset(self.body)
        self.body.set_spacing(12)
        self.body.set_margin_bottom(24)
        if name == "Home":
            first = self.home()
        elif name == "Discover":
            first = self.discover()
        elif name == "Apps":
            heading = Gtk.Box(spacing=12)
            heading.pack_start(label("Your apps", "page-title"), True, True, 0)
            first = button("App Store", lambda: self.show_page("Store"), "tonal")
            heading.pack_end(first, False, False, 0)
            self.body.pack_start(heading, False, False, 0)
            self.body.pack_start(scroller(self.grid(self.apps, include_add=True)), True, True, 0)
        elif name == "Search":
            first = self.search()
        elif name in ("Settings", "Profiles", "Updates", "Store"):
            first = {"Settings": self.settings_page, "Profiles": self.profile_page,
                     "Updates": self.updates_page, "Store": self.store_page}[name]()
        self.body.show_all()
        if first:
            first.grab_focus()
        return first

    def home(self):
        title, detail, meta, scene, video = FEATURES[self.feature]
        hero = Gtk.Overlay()
        hero.add(Landscape(scene))
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        content.set_halign(Gtk.Align.START)
        content.set_valign(Gtk.Align.CENTER)
        content.set_margin_start(38)
        source = Gtk.Box(spacing=9)
        source.add(self.mark("youtube", 27))
        source.add(label("YouTube", "source"))
        content.add(source)
        content.add(label(title, "hero-title"))
        content.add(label(meta, "metadata"))
        desc = label(detail, "hero-note")
        desc.set_line_wrap(True)
        desc.set_max_width_chars(38)
        content.add(desc)
        actions = Gtk.Box(spacing=8)
        actions.set_margin_top(12)
        app = next(a for a in self.builtins if a["id"] == "youtube")
        primary = button("Watch on YouTube", lambda: self.launch(dict(app, url=f"https://www.youtube.com/tv#/watch?v={video}"), True), "primary")
        actions.add(primary)
        actions.add(icon_button("go-next-symbolic", "Next film", self.next_feature, "round next"))
        content.add(actions)
        hero.add_overlay(content)
        hero.set_size_request(-1, 255)
        self.body.pack_start(hero, True, True, 0)
        shelf = Gtk.Box(spacing=14)
        shelf.set_margin_top(8)
        shelf.pack_start(label("Your apps", "heading"), True, True, 0)
        shelf.pack_end(button("All apps", lambda: self.show_page("Apps"), "text-action"), False, False, 0)
        self.body.pack_start(shelf, False, False, 0)
        dock = Gtk.Box(spacing=12)
        for app in self.apps:
            dock.pack_start(self.tile(app), False, False, 0)
        scroll = scroller(dock, horizontal=True)
        scroll.set_min_content_height(self.tile_size()[1] + 8)
        self.body.pack_start(scroll, False, False, 0)
        return primary

    def next_feature(self):
        self.feature = (self.feature + 1) % len(FEATURES)
        self.show_page("Home")

    def mark(self, app_id, size):
        if app_id not in self.marks:
            self.marks[app_id] = GdkPixbuf.Pixbuf.new_from_file(str(Path(__file__).with_name("art") / (app_id + ".png")))
        pix = self.marks[app_id]
        factor = size / max(pix.get_width(), pix.get_height())
        return Gtk.Image.new_from_pixbuf(pix.scale_simple(max(1, round(pix.get_width()*factor)), max(1, round(pix.get_height()*factor)), GdkPixbuf.InterpType.BILINEAR))

    def tile_size(self):
        width = self.window.get_allocated_width()
        if width < 320:
            width = min(1280, self.window.get_screen().get_width())
        available = max(260, width - 2 * GUTTER)
        columns = max(1, min(5, (available + 12) // 194))
        tile_width = min(290, (available - (columns - 1) * 12) // columns)
        return tile_width, round(tile_width * 0.50)

    def tile(self, app):
        branded = app["id"] in {a["id"] for a in self.builtins}
        tile = styled(Gtk.Button(), "tile tile-" + (app["id"] if branded else "custom"))
        tile.set_size_request(*self.tile_size())
        tile.set_halign(Gtk.Align.START)
        tile.set_valign(Gtk.Align.START)
        group = Gtk.Box(spacing=9, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        if branded:
            group.add(self.mark(app["id"], 41))
        else:
            group.add(Gtk.Image.new_from_icon_name(app.get("icon", "web-browser-symbolic"), Gtk.IconSize.LARGE_TOOLBAR))
        text = label(app["name"], "tile-name")
        text.set_max_width_chars(9)
        text.set_ellipsize(Pango.EllipsizeMode.END)
        group.add(text)
        tile.add(group)
        tile.get_accessible().set_name(app["name"])
        tile.connect("clicked", lambda *_: self.launch(app))
        return tile

    def grid(self, apps, include_add=False):
        grid = Gtk.Grid(column_spacing=12, row_spacing=12, halign=Gtk.Align.START, valign=Gtk.Align.START)
        tiles = [self.tile(app) for app in apps]
        if include_add and len(custom_apps(self.settings_path)) < 15:
            add = button("+  Web app", self.add_app, "tile tile-custom")
            add.set_size_request(*self.tile_size())
            tiles.append(add)
        cols = max(1, min(7, (max(320, self.window.get_allocated_width()) - 2 * GUTTER + 12) // (self.tile_size()[0] + 12)))
        for i, tile in enumerate(tiles):
            grid.attach(tile, i % cols, i // cols, 1, 1)
        return grid

    def discover(self):
        self.body.pack_start(label("Discover", "page-title"), False, False, 0)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for category in ("Film & TV", "Video", "Music", "On this device"):
            matches = [a for a in self.apps if a["category"] == category]
            if matches:
                content.add(label(category, "heading"))
                content.add(self.grid(matches))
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

    def launch(self, app, navigate=False):
        try:
            if app["id"] in self.natives:
                self.launcher.native(app["id"], self.store.binary(self.natives[app["id"]]))
            else:
                self.launcher.activate(app, navigate)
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

    def row(self, title, icon, callback, detail=""):
        item = styled(Gtk.Button(), "action-row")
        content = Gtk.Box(spacing=15)
        content.add(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.LARGE_TOOLBAR))
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        texts.add(label(title, "row-title"))
        if detail:
            sub = label(detail, "dim")
            sub.set_line_wrap(True)
            texts.add(sub)
        content.pack_start(texts, True, True, 0)
        content.add(Gtk.Image.new_from_icon_name("go-next-symbolic", Gtk.IconSize.MENU))
        item.add(content)
        item.get_accessible().set_name(title)
        item.connect("clicked", lambda *_: callback())
        return item

    def page_list(self, title):
        self.body.pack_start(label(title, "page-title"), False, False, 0)
        items = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.body.pack_start(scroller(items), True, True, 0)
        return items

    def settings_page(self):
        items = self.page_list("Settings")
        update = self.row("Software updates", "software-update-available-symbolic", lambda: self.show_page("Updates"),
                          "Check GitHub for a new version of Frostline")
        items.add(update)
        items.add(self.row("Household profiles", "system-users-symbolic", lambda: self.show_page("Profiles"), self.profiles.names[self.profiles.active]))
        for name, (detail, cmd) in TOOLS.items():
            items.add(self.row(name, TOOL_ICONS[name], lambda c=cmd: self.run_tool(c), detail))
        items.add(self.row("Power", "system-shutdown-symbolic", self.power))
        return update

    def quick_panel(self):
        if self.drawer:
            self.close_drawer()
            return
        self.before_drawer = self.window.get_focus()
        self.frame.set_sensitive(False)
        self.drawer = Gtk.Overlay()
        shade = styled(Gtk.EventBox(), "scrim")
        shade.connect("button-press-event", lambda *_: self.close_drawer() or True)
        self.drawer.add(shade)
        card = styled(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8), "drawer")
        card.set_halign(Gtk.Align.END)
        card.set_valign(Gtk.Align.FILL)
        card.set_size_request(min(385, max(270, self.window.get_allocated_width() // 2)), -1)
        card.set_margin_top(12)
        card.set_margin_end(12)
        card.set_margin_bottom(12)
        title = Gtk.Box()
        title.pack_start(label("Quick settings", "heading"), True, True, 0)
        title.pack_end(icon_button("window-close-symbolic", "Close quick settings", self.close_drawer, "round"), False, False, 0)
        card.pack_start(title, False, False, 0)
        items = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        first = self.row("Switch profile", "system-users-symbolic", lambda: self.show_page("Profiles"), self.profiles.names[self.profiles.active])
        items.add(first)
        for name in ("Wi-Fi", "Bluetooth", "Audio"):
            items.add(self.row(name, TOOL_ICONS[name], lambda c=TOOLS[name][1]: self.open_tool(c)))
        items.add(self.row("All settings", "preferences-system-symbolic", lambda: self.show_page("Settings")))
        items.add(self.row("Power", "system-shutdown-symbolic", self.power))
        card.pack_start(scroller(items), True, True, 0)
        self.drawer.add_overlay(card)
        self.overlay.add_overlay(self.drawer)
        self.drawer.show_all()
        first.grab_focus()

    def close_drawer(self):
        if self.drawer:
            self.drawer.destroy()
            self.drawer = None
            self.frame.set_sensitive(True)
            if self.before_drawer and self.before_drawer.get_mapped():
                self.before_drawer.grab_focus()

    def open_tool(self, cmd):
        self.close_drawer()
        self.run_tool(cmd)

    def profile_page(self):
        items = self.page_list("Household profiles")
        active = None
        for key, name in self.profiles.names.items():
            current = key == self.profiles.active
            row = self.row(name, "avatar-default-symbolic", lambda k=key: self.switch_profile(k),
                           "Current profile" if current else "")
            items.add(row)
            if current:
                active = row
        items.add(self.row("Add profile", "list-add-symbolic", self.new_profile))
        return active

    def new_profile(self):
        dlg = Gtk.Dialog(title="Add household profile", transient_for=self.window, modal=True)
        area = dlg.get_content_area()
        area.set_border_width(24)
        area.set_spacing(10)
        area.add(label("Profile name", "heading"))
        entry = Gtk.Entry(max_length=24)
        n = 1
        while f"Person {n}" in self.profiles.names.values():
            n += 1
        entry.set_text(f"Person {n}")
        area.add(entry)
        dlg.add_button("Cancel", Gtk.ResponseType.CANCEL)
        ok = dlg.add_button("Create profile", Gtk.ResponseType.OK)
        dlg.show_all()
        ok.grab_focus()
        result = dlg.run()
        name = entry.get_text()
        dlg.destroy()
        if result == Gtk.ResponseType.OK:
            try:
                key = self.profiles.add(name)
                self.switch_profile(key)
            except (OSError, ValueError) as exc:
                self.notice(str(exc))

    def switch_profile(self, key):
        if self.store_busy:
            self.notice("Wait for the app download to finish.")
            return
        if key != self.profiles.active:
            self.launcher.close_all()
            self.profiles.select(key)
            self.launcher = AppWindows(key)
            self.load_library()
            self.avatar.set_label(self.profiles.names[key][0].upper())
            self.store_message = ""
        self.show_page("Home")

    def background(self, work, done):
        def worker():
            try:
                result, error = work(), None
            except Exception as exc:
                result, error = None, str(exc)
            def deliver():
                done(result, error)
                return GLib.SOURCE_REMOVE
            GLib.idle_add(deliver)
        threading.Thread(target=worker, daemon=True).start()

    def updates_page(self):
        items = self.page_list("Software updates")
        items.add(label("Installed version " + self.local_version, "metadata"))
        msg = label(self.update_message or "Check for a Frostline update on GitHub.", "hero-note")
        msg.set_line_wrap(True)
        items.add(msg)
        apply = self.update_info and self.update_info.get("available") and not self.installing
        check = self.row("Check for updates", "view-refresh-symbolic", lambda: self.update(False))
        check.set_sensitive(not (self.checking or self.installing))
        if apply:
            install = self.row("Install " + self.update_info["version"], "software-install-symbolic", lambda: self.update(True))
            items.add(install)
        items.add(check)
        if self.restart_needed:
            restart = self.row("Restart device", "system-reboot-symbolic", self.power)
            items.add(restart)
        return install if apply else check

    def update(self, apply):
        if self.installing or self.checking:
            return
        command = [str(Path(__file__).with_name("updates.py")), "check"]
        if apply:
            if not self.update_info or not self.update_info["available"]:
                return
            command = ["pkexec", str(Path(__file__).with_name("updates.py")), "install", self.update_info["version"]]
        self.installing, self.checking = apply, not apply
        self.update_message = "Downloading, verifying and installing…" if apply else "Checking GitHub…"
        self.show_page("Updates")

        def run():
            proc = subprocess.run(command, capture_output=True, text=True)
            try:
                data = json.loads(proc.stdout)
            except ValueError:
                raise RuntimeError("Update authorization was cancelled or the helper could not start.") from None
            if proc.returncode:
                raise RuntimeError(data.get("error", "Update failed."))
            return data

        def done(data, error):
            self.installing = self.checking = False
            if error:
                self.update_message = "Could not complete the update. " + error
            elif apply:
                self.local_version = data["installed"]
                self.restart_needed = True
                self.update_info = None
                self.update_message = "Installed " + self.local_version + ". Restart to use the new version."
            else:
                self.update_info = data
                self.update_message = "Version " + data["version"] + " is available." if data["available"] else "You’re up to date."
            if self.page == "Updates":
                self.show_page("Updates")
        self.background(run, done)

    def store_page(self):
        items = self.page_list("App Store")
        if self.store_message:
            status = label(self.store_message, "dim")
            status.set_line_wrap(True)
            items.add(status)
        online = {a["id"]: a for a in self.catalog or []}
        listings = {**self.natives, **online}
        first = None
        for app_id, app in listings.items():
            installed = self.natives.get(app_id)
            if installed and app["version"] == installed["version"]:
                action = self.row("Open " + app["name"], app["icon"], lambda a=app: self.launch(a), app["description"])
                items.add(action)
                remove = button("Remove " + app["name"], lambda a=app: self.store_action(a, True), "text-action")
                remove.set_sensitive(not self.store_busy)
                items.add(remove)
            else:
                action = self.row(("Update " if installed else "Install ") + app["name"], app["icon"],
                                  lambda a=app: self.store_action(a), app["description"])
                action.set_sensitive(not self.store_busy)
                items.add(action)
            first = first or action
        refresh = self.row("Refresh catalog", "view-refresh-symbolic", self.fetch_store)
        refresh.set_sensitive(not self.store_busy)
        items.add(refresh)
        if self.catalog is None and not self.store_message and not self.store_busy:
            GLib.idle_add(self.fetch_store)
        return first or refresh

    def fetch_store(self):
        if not self.store_busy:
            self.store_task(catalog, "Checking GitHub…", "Catalog updated.", refresh=True)
        return False

    def store_action(self, app, remove=False):
        if not self.store_busy:
            operation = self.store.remove if remove else self.store.install
            self.store_task(lambda: operation(app),
                            "Removing…" if remove else "Downloading and verifying…",
                            app["name"] + (" removed." if remove else " installed."))

    def store_task(self, work, busy, success, refresh=False):
        self.store_busy = True
        self.store_message = busy
        self.show_page("Store")
        def done(result, error):
            self.store_busy = False
            if refresh and not error:
                self.catalog = result
            self.store_message = "Could not complete the request. " + error if error else success
            self.load_library()
            if self.page == "Store":
                self.show_page("Store")
        self.background(work, done)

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
            self.load_library()
            self.show_page("Apps")

    def do_shutdown(self):
        self.launcher.close_all()
        Gtk.Application.do_shutdown(self)


if __name__ == "__main__":
    sys.exit(Frostline().run(sys.argv))
