"""Run on a disposable X display. Uses real GTK controls without opening provider websites."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shell"))
from home import Frostline, Gtk, Gdk, GLib


def children(widget):
    yield widget
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            yield from children(child)


def pump():
    while Gtk.events_pending():
        Gtk.main_iteration()


def press(app, key):
    event = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
    event.keyval = Gdk.keyval_from_name(key)
    app.window.emit("key-press-event", event)
    pump()


app = Frostline()
assert app.register(None)
app.activate()
pump()
assert app.window.get_realized()
assert app.window.get_focus().get_label() == "Watch on YouTube"
press(app, "Down")
assert app.window.get_focus().get_accessible().get_name() == "Stremio"
press(app, "Right")
assert app.window.get_focus().get_accessible().get_name() == "Netflix"
press(app, "Escape")
press(app, "Right")
assert app.window.get_focus().get_accessible().get_name() == "Next featured app"
app.window.get_focus().clicked()
assert app.window.get_focus().get_label() == "Listen on Spotify"
for expected in ("Open Stremio", "Watch on YouTube"):
    press(app, "Right")
    app.window.get_focus().clicked()
    assert app.window.get_focus().get_label() == expected
film = next(w for w in children(app.body) if isinstance(w, Gtk.Button)
            and w.get_accessible().get_name() == "Film & TV")
film.clicked()
pump()
entry = app.window.get_focus()
assert app.page == "Search" and entry.get_text() == "Film & TV"
entry.emit("search-changed")
assert {w.get_accessible().get_name() for w in children(app.body)
        if isinstance(w, Gtk.Button)} == {"Stremio", "Netflix", "Disney+"}
for name in ("Discover", "Apps", "Settings", "Search"):
    app.nav[name].clicked()
    pump()
    assert app.page == name
entry = next(w for w in children(app.body) if isinstance(w, Gtk.SearchEntry))
entry.set_text("disney")
entry.emit("search-changed")
results = [w for w in children(app.body) if isinstance(w, Gtk.Button)]
assert [w.get_accessible().get_name() for w in results] == ["Disney+"]
entry.set_text("zzzzz")
entry.emit("search-changed")
assert any(isinstance(w, Gtk.Label) and "No matching" in w.get_text() for w in children(app.body))
press(app, "Escape")
assert app.page == "Home"


def test_panel():
    assert app.dialog.get_title() == "Quick settings"
    assert sum(isinstance(w, Gtk.Button) for w in children(app.dialog)) >= 8
    app.dialog.response(Gtk.ResponseType.APPLY)
    return False


GLib.idle_add(test_panel)
press(app, "F2")
assert app.page == "Settings"
print("GTK smoke passed: Home, focus, feature selection, pages, search, back and quick settings")
