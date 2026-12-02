"""A remote-operated countdown timer for Frostline."""
import math
import time
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk

win = Gtk.Window(title="Frostline Timer")
win.set_wmclass("fl-timer", "Frostline-fl-timer")
win.fullscreen()
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
win.add(box)
face = Gtk.Label()
box.add(face)
controls = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER)
box.add(controls)
minutes, deadline, remaining = 5, None, 300


def refresh():
    global deadline, remaining
    if deadline is not None:
        remaining = max(0, math.ceil(deadline - time.monotonic()))
        if remaining == 0:
            deadline = None
            toggle.set_label("Start again")
            win.get_display().beep()
    face.set_markup(f'<span size="96000" weight="bold">{remaining//60:02}:{remaining%60:02}</span>')
    return True


def adjust(delta):
    global minutes, remaining, deadline
    minutes = min(180, max(1, minutes + delta))
    remaining, deadline = minutes * 60, None
    toggle.set_label("Start")
    refresh()


def start(*_):
    global deadline, remaining
    if deadline is None:
        if not remaining:
            remaining = minutes * 60
        deadline = time.monotonic() + remaining
        toggle.set_label("Pause")
    else:
        refresh()
        deadline = None
        toggle.set_label("Resume")


for title, cb in (("− 1 min", lambda *_: adjust(-1)), ("Start", start), ("+ 1 min", lambda *_: adjust(1)), ("Close", lambda *_: win.destroy())):
    b = Gtk.Button(label=title)
    if title == "Start":
        toggle = b
    b.connect("clicked", cb)
    controls.add(b)
win.connect("key-press-event", lambda w, e: (w.destroy() or True) if Gdk.keyval_name(e.keyval) in ("Escape","XF86Back") else False)
win.connect("destroy", Gtk.main_quit)
Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)
win.show_all()
toggle.grab_focus()
refresh()
GLib.timeout_add(250, refresh)
Gtk.main()
