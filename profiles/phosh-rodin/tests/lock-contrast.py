#!/usr/bin/python3
"""Raster test of the default dark wallpaper, not a screenshot or PAM test."""
import math
from pathlib import Path
import sys

import gi
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import GdkPixbuf, Gio

# Phosh v0.59.0 src/stylesheet/{adwaita-dark,common}.css: foreground
# white; active/focused keypad background = 30% foreground; hint = 55%.
L = tuple(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
          for v in (i/255 for i in range(256)))


def luminance(rgb):
    return sum(a*L[c] for a, c in zip((.2126, .7152, .0722), rgb))


def white_over(rgb, alpha):
    return [math.floor(255*alpha + c*(1-alpha) + .5) for c in rgb]


def cover(image, w, h):
    # Match phosh_utils_pixbuf_scale_to_min(): cover, centered crop,
    # integral C offsets (truncate toward 0), bilinear sampling.
    iw, ih = image.get_width(), image.get_height()
    factor = max(w/iw, h/ih)
    nw, nh = math.floor(iw*factor+.5), math.floor(ih*factor+.5)
    dest = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, w, h)
    image.scale(dest, 0, 0, w, h, int((w-nw)/2), int((h-nh)/2),
                factor, factor, GdkPixbuf.InterpType.BILINEAR)
    return dest


def score(image):
    w, h, stride = image.get_width(), image.get_height(), image.get_rowstride()
    data = image.get_pixels()
    colours = set()
    for y in range(h):
        row = data[y*stride:y*stride+w*4]
        colours.update(zip(row[0::4], row[1::4], row[2::4], row[3::4]))
    if any(c[3] != 255 for c in colours):
        raise ValueError('wallpaper pixels must be opaque; cannot infer the underlying layer')
    plain = min(1.05/(luminance(c)+.05) for c in colours)
    held = min(1.05/(luminance(white_over(c[:3], .30))+.05) for c in colours)
    hint = min((luminance(white_over(c[:3], .55))+.05)/(luminance(c)+.05) for c in colours)
    return plain, held, hint


if __name__ == '__main__':
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]/'data/lockscape.svg'
    # Phosh loads the intrinsic SVG peer through GIO/GdkPixbuf before scaling.
    stream = Gio.File.new_for_path(str(path)).read(None)
    try:
        image = GdkPixbuf.Pixbuf.new_from_stream(stream, None)
    finally:
        stream.close(None)
    ok = True
    for w, h in ((1220, 2712), (390, 868), (407, 904)):
        values = score(cover(image, w, h))
        print(f'{w}×{h}: white {values[0]:.2f}:1; pressed PIN {values[1]:.2f}:1; hint {values[2]:.2f}:1')
        ok = ok and min(values) >= 4.5
    if not ok:
        raise SystemExit('contrast < 4.5:1 against the default wallpaper')
