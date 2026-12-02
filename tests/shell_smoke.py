"""Drive the real widgets on a disposable display and capture the release UI."""
import os
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

state = TemporaryDirectory()
os.environ.update(XDG_CONFIG_HOME=state.name + "/config", XDG_DATA_HOME=state.name + "/data", FROSTLINE_WINDOWED="1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shell"))
from home import Frostline, Gtk, Gdk


def children(w):
    yield w
    if isinstance(w, Gtk.Container):
        for child in w.get_children():
            yield from children(child)


def pump():
    deadline = time.monotonic() + 0.18
    while time.monotonic() < deadline:
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(0.006)


def capture(name):
    pump()
    g = app.window.get_window()
    g.process_updates(True)
    pix = Gdk.pixbuf_get_from_window(g, 0, 0, *app.window.get_size())
    path = Path(os.environ.get("FROSTLINE_SHOTS", "dist/screens"))
    path.mkdir(exist_ok=True, parents=True)
    pix.savev(str(path / (name + ".png")), "png", [], [])


def press(key):
    e = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
    e.keyval = Gdk.keyval_from_name(key)
    app.window.emit("key-press-event", e)
    pump()


app = Frostline()
assert app.register(None)
app.activate()
pump()
assert app.window.get_focus().get_label() == "Watch on YouTube"
capture("home")
press("Right")
assert app.window.get_focus().get_accessible().get_name() == "Next film"
app.window.get_focus().clicked()
assert app.feature == 1
press("F2")
assert app.drawer and len([w for w in Gtk.Window.list_toplevels() if w.get_visible()]) == 1
for direction in ("Down", "Right", "Up", "Left"):
    press(direction)
    assert app.window.get_focus().is_ancestor(app.drawer)
capture("drawer")
press("Escape")
assert not app.drawer and app.frame.get_sensitive()
app.show_page("Apps")
capture("apps")
tiles = [w for w in children(app.body) if isinstance(w, Gtk.Button) and w.get_style_context().has_class("tile")]
assert len(tiles) == 6 and len({w.get_size_request()[:] for w in tiles}) == 1
assert len({(w.get_allocated_width(), w.get_allocated_height()) for w in tiles}) == 1
assert tiles[0].get_allocated_width() >= 160 and tiles[0].get_allocated_height() >= 85
app.show_page("Settings").clicked()
assert app.page == "Updates"
app.show_page("Profiles")
key = app.profiles.add("Guest")
app.switch_profile(key)
assert app.profiles.active == key and app.page == "Home"
app.show_page("Search").set_text("disney")
entry = next(w for w in children(app.body) if isinstance(w, Gtk.SearchEntry))
entry.emit("search-changed")
assert [w.get_accessible().get_name() for w in children(app.body) if isinstance(w, Gtk.Button)] == ["Disney+"]
print("TV controls, uniform grid, profile switching and updater entry passed")
