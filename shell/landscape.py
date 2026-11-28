"""Paint the bundled featured artwork and keep redraws cheap on a TV."""
from pathlib import Path

import cairo
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gtk


class Landscape(Gtk.DrawingArea):
    def __init__(self, scene):
        super().__init__()
        self.image = GdkPixbuf.Pixbuf.new_from_file(str(Path(__file__).with_name("art") / scene))
        self.cache = None
        self.connect("draw", self.paint)

    def paint(self, widget, context):
        w, h = self.get_allocated_width(), self.get_allocated_height()
        if not self.cache or (w, h) != (self.cache.get_width(), self.cache.get_height()):
            self.cache = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
            cr = cairo.Context(self.cache)
            iw, ih = self.image.get_width(), self.image.get_height()
            scale = max(w / iw, h / ih)
            cr.save()
            cr.translate((w - iw * scale) * .8, (h - ih * scale) * .5)
            cr.scale(scale, scale)
            Gdk.cairo_set_source_pixbuf(cr, self.image, 0, 0)
            cr.get_source().set_extend(cairo.EXTEND_PAD)
            cr.paint()
            cr.restore()
            # The left scrim keeps text legible. The bottom edge meets the app shelf.
            for gradient, stops in (
                (cairo.LinearGradient(0, 0, w * .70, 0), ((0, .91), (.55, .68), (1, 0))),
                (cairo.LinearGradient(0, h * .57, 0, h), ((0, 0), (.65, .35), (1, 1))),
            ):
                for offset, alpha in stops:
                    gradient.add_color_stop_rgba(offset, 16 / 255, 17 / 255, 22 / 255, alpha)
                cr.set_source(gradient)
                cr.paint()
        context.set_source_surface(self.cache, 0, 0)
        context.paint()
        return False
