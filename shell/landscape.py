"""Couch-distance feature art with an opaque reading surface on the left."""
from pathlib import Path
import cairo
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gtk


class Landscape(Gtk.DrawingArea):
    def __init__(self, scene):
        super().__init__()
        self.image = GdkPixbuf.Pixbuf.new_from_file(str(Path(__file__).with_name("art") / scene))
        self.connect("draw", self.paint)
        self.cache = None

    def paint(self, widget, context):
        w, h = self.get_allocated_width(), self.get_allocated_height()
        if self.cache is None or (w, h) != (self.cache.get_width(), self.cache.get_height()):
            self.cache = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
            cr = cairo.Context(self.cache)
            radius = min(36, h / 6)
            import math
            for x, y, start in ((w-radius, radius, -90), (w-radius, h-radius, 0),
                                (radius, h-radius, 90), (radius, radius, 180)):
                cr.arc(x, y, radius, math.radians(start), math.radians(start+90))
            cr.close_path()
            cr.clip()
            cr.set_source_rgb(.115, .105, .13)
            cr.paint()
            iw, ih = self.image.get_width(), self.image.get_height()
            scale = max(w * .64 / iw, h / ih)
            cr.save()
            cr.translate(w - iw * scale, (h - ih * scale) * .36)
            cr.scale(scale, scale)
            Gdk.cairo_set_source_pixbuf(cr, self.image, 0, 0)
            cr.paint()
            cr.restore()
            fade = cairo.LinearGradient(w * .29, 0, w * .70, 0)
            for offset, alpha in ((0, 1), (.20, .98), (.46, .80), (.76, .28), (1, 0)):
                fade.add_color_stop_rgba(offset, .115, .105, .13, alpha)
            cr.set_source(fade)
            cr.paint()
        context.set_source_surface(self.cache, 0, 0)
        context.paint()
        return False
