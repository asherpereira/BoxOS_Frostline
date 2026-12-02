"""Browse local photographs from Pictures using a TV remote."""
from pathlib import Path
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib

folder = Path(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or Path.home() / "Pictures")
photos = sorted(p for p in folder.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
index = 0
win = Gtk.Window(title="Frostline Gallery")
win.set_wmclass("fl-gallery", "Frostline-fl-gallery")
win.fullscreen()
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=24)
win.add(box)
image = Gtk.Image()
box.pack_start(image, True, True, 0)
caption = Gtk.Label()
box.add(caption)
actions = Gtk.Box(halign=Gtk.Align.CENTER, spacing=12)
box.add(actions)


def show(step=0):
    global index
    if not photos:
        caption.set_text(f"Add photos to {folder} and reopen Gallery.")
        return
    index = (index + step) % len(photos)
    width, height = win.get_size()
    try:
        pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(photos[index]), max(320, width - 80), max(240, height - 155), True)
        image.set_from_pixbuf(pix.apply_embedded_orientation())
        caption.set_text(f"{photos[index].name}    {index+1} / {len(photos)}")
    except GLib.Error:
        image.clear()
        caption.set_text(f"Could not read {photos[index].name}")


def key(w, event):
    name = Gdk.keyval_name(event.keyval)
    if name in ("Escape", "XF86Back"):
        w.destroy()
    elif name in ("Left", "Right"):
        show(1 if name == "Right" else -1)
    else:
        return False
    return True


for text, cb in (("Previous", lambda *_: show(-1)), ("Next", lambda *_: show(1)), ("Close", lambda *_: win.destroy())):
    b = Gtk.Button(label=text)
    b.connect("clicked", cb)
    actions.add(b)
win.connect("key-press-event", key)
win.connect("destroy", Gtk.main_quit)
Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)
win.show_all()
GLib.idle_add(show)
Gtk.main()
