#!/usr/bin/env python3
"""Generate *staged* Silica defaults; fail closed on uncalibrated output geometry."""
# SPDX-License-Identifier: MIT
import argparse
import json
from fractions import Fraction
from pathlib import Path
from math import floor
from decimal import Decimal
PANEL = Path(__file__).with_name('panel-profile.json')
def render(board, size, pixel_ratio):
    p = json.loads(PANEL.read_text())
    if board != p['board'] or list(size) != p['panel_native_px'] or p['coordinate_system'] != 'portrait-native-top-left-half-open':
        raise ValueError('not the native portrait Rodin coordinate space; no cutout applied')
    x,y,r,b = p['cutout_envelope_xyxy_px']
    if not 0 <= x < r <= size[0] or not 0 <= y < b <= size[1] or y != 0:
        raise ValueError('invalid top cutout')
    ratio = Fraction(str(pixel_ratio))
    if not Fraction(1) <= ratio <= Fraction(4):
        raise ValueError('Silica Theme.pixelRatio must be explicitly calibrated within 1..4')
    step = Fraction(1,2) if ratio > 2 else Fraction(1,4)
    icons = max(Fraction(1),min(Fraction(5,2), floor(ratio/step+Fraction(1,2))*step))
    def decimal(v):
        return str(float(v))
    # GVariant nested integer arrays: x,y,width,height in portrait native display coordinates.
    return ('[desktop/sailfish/silica]\n'
            f'cutouts=[[{x},{y},{r-x},{b-y}]]\n'
            f'theme_pixel_ratio={decimal(ratio)}\n'
            f"theme_icon_subdir='z{decimal(icons)}'\n")
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--board',required=True)
    ap.add_argument('--native-size',nargs=2,type=int,required=True)
    ap.add_argument('--silica-ratio',type=Decimal,required=True)
    a=ap.parse_args()
    print(render(a.board,a.native_size,a.silica_ratio),end='')
