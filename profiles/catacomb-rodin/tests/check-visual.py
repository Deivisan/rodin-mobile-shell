#!/usr/bin/env python3
"""Pango font raster metrics + WCAG contrast over the actual CSS colors (not DSI)."""
import ctypes as c
from ctypes.util import find_library
from pathlib import Path
import re

PANGO = c.CDLL(find_library("pango-1.0"))
CAIRO = c.CDLL(find_library("pangocairo-1.0"))
GOBJ = c.CDLL(find_library("gobject-2.0"))
ptr = c.c_void_p
def func(lib, name, restype, *args):
    f=getattr(lib,name);f.restype=restype;f.argtypes=args;return f
fm = func(CAIRO,"pango_cairo_font_map_get_default",ptr)()
ctx = func(PANGO,"pango_font_map_create_context",ptr,ptr)(fm)
layout = func(PANGO,"pango_layout_new",ptr,ptr)(ctx)
desc = func(PANGO,"pango_font_description_from_string",ptr,c.c_char_p)
set_size = func(PANGO,"pango_font_description_set_absolute_size",None,ptr,c.c_double)
set_desc = func(PANGO,"pango_layout_set_font_description",None,ptr,ptr)
set_text = func(PANGO,"pango_layout_set_text",None,ptr,c.c_char_p,c.c_int)
size = func(PANGO,"pango_layout_get_pixel_size",None,ptr,ptr,ptr)
unref = func(GOBJ,"g_object_unref",None,ptr)
free = func(PANGO,"pango_font_description_free",None,ptr)

css=(Path(__file__).resolve().parents[1]/"panel.css").read_text()
rules = {k.strip():dict((key.strip(),value.strip()) for key,value in
                       re.findall(r'([\w-]+):\s*([^;]+);',block)) for k,block in
                       re.findall(r'([^{}]+)\{([^}]+)\}',css)}
font = rules["*"]["font-family"].split(",")[0].strip('"')
pixels = int(rules["*"]["font-size"].removesuffix("px"))

def measure(text, weight=None):
    fontdesc=desc((font + (" Bold" if weight else "")).encode())
    set_size(fontdesc, pixels*1024.0)
    set_desc(layout,fontdesc)
    set_text(layout,text.encode(),-1)
    w,h=c.c_int(),c.c_int()
    size(layout,c.byref(w),c.byref(h))
    free(fontdesc)
    return w.value,h.value

def luminance(color):
    rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    return sum(w*(v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4)
               for w,v in zip((0.2126,0.7152,0.0722),rgb))

def ratio(fg,bg):
    a,b=sorted([luminance(fg),luminance(bg)])
    return (b+.05)/(a+.05)

background=rules["window#waybar"]["background-color"]
contrast={"clock": ratio(rules["window#waybar"]["color"],background),
          "host status": ratio(rules["#custom-rodin-status"]["color"],background),
          "Apps": ratio(rules["#custom-apps"]["color"],rules["#custom-apps"]["background-color"])}
for name,r in contrast.items():
    assert r>=4.5
    print(f"{name}: {r:.2f}:1")
clock=measure("23:59",True); host=measure("Wi-Fi · 100%"); apps=measure("Apps  ▦",True)
px=lambda selector,key: int(rules[selector][key].removesuffix("px"))
padding=lambda selector:int(rules[selector]["padding"].split()[1].removesuffix("px"))
clock_w = clock[0]+2*padding("#clock")
host_w = host[0]+2*padding("#custom-rodin-status")
apps_w = max(apps[0],px("#custom-apps","min-width"))+2*padding("#custom-apps")
apps_margin=int(rules["#custom-apps"]["margin"].split()[1].removesuffix("px"))
assert px("#custom-apps","min-height")>=48
assert max(clock[1],host[1],apps[1])<=48
for viewport in (390,407):
    free_space=viewport-clock_w-host_w-apps_w-apps_margin
    assert free_space>=12
    print(f"{viewport}px @font {pixels}px: clock={clock_w}, status={host_w}, "
          f"apps={apps_w+apps_margin}, spare={free_space}")
unref(layout);unref(ctx)
