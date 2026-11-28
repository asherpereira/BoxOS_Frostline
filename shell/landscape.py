"""Scalable aurora and mountain artwork for the home screen."""
import math
import random

import cairo
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk


def draw_sky(cr, width, height):
    cr.scale(width, height)
    sky = cairo.LinearGradient(0, 0, .9, 1)
    sky.add_color_stop_rgb(0, .043, .083, .14)
    sky.add_color_stop_rgb(.55, .054, .145, .21)
    sky.add_color_stop_rgb(1, .19, .38, .44)
    cr.set_source(sky)
    cr.paint()
    sun = cairo.RadialGradient(.77, .62, 0, .77, .62, .46)
    sun.add_color_stop_rgba(0, .70, .99, .87, .89)
    sun.add_color_stop_rgba(.37, .35, .85, .72, .38)
    sun.add_color_stop_rgba(1, .1, .5, .6, 0)
    cr.set_source(sun)
    cr.paint()
    # Fixed stars and ridges keep the scene stable as the display is resized.
    rng = random.Random(2481)
    for _ in range(155):
        x, y = rng.random(), rng.uniform(.02, .74)
        cr.rectangle(x, y, 1.2 / width, 1.2 / height)
        cr.set_source_rgba(.85, .96, 1, rng.uniform(.17, .7))
        cr.fill()
    for i in range(460):
        x = .28 + i / 600
        wave = .22 + .13 * math.sin(x * 8) + .042 * math.sin(x * 19)
        tail = .2 + .16 * math.sin(x * 4.8) ** 2
        aurora = cairo.LinearGradient(0, wave - tail, 0, wave + .14)
        aurora.add_color_stop_rgba(0, .31, .88, .78, 0)
        aurora.add_color_stop_rgba(.67, .45, .97, .77, .19 + .09 * math.sin(i / 19))
        aurora.add_color_stop_rgba(1, .63, .92, .96, 0)
        cr.set_source(aurora)
        cr.rectangle(x, wave - tail, .0020, tail + .14)
        cr.fill()
    for level, color in enumerate(((.18, .36, .42), (.10, .24, .32), (.05, .14, .20), (.039, .095, .14))):
        cr.move_to(0, 1)
        for i in range(201):
            x = i / 200
            elevation = .63 + level * .095
            elevation += .09 * math.sin(8 * x + 2.1 * level) + .055 * math.sin(14 * x + level)
            elevation += .028 * math.sin(33 * x + level) + rng.uniform(-.008, .008)
            cr.line_to(x, elevation)
        cr.line_to(1, 1)
        cr.close_path()
        cr.set_source_rgb(*color)
        cr.fill()
    shade = cairo.LinearGradient(0, 0, .76, 0)
    shade.add_color_stop_rgba(0, .035, .070, .118, .96)
    shade.add_color_stop_rgba(.55, .035, .070, .118, .61)
    shade.add_color_stop_rgba(1, .035, .070, .118, 0)
    cr.set_source(shade)
    cr.paint()


class Landscape(Gtk.DrawingArea):
    def __init__(self):
        super().__init__()
        self.cache = None
        self.connect("draw", self.paint)

    def paint(self, widget, context):
        w, h = self.get_allocated_width(), self.get_allocated_height()
        if not self.cache or self.cache.get_width() != w or self.cache.get_height() != h:
            self.cache = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
            draw_sky(cairo.Context(self.cache), w, h)
        context.set_source_surface(self.cache, 0, 0)
        context.paint()
        return False
