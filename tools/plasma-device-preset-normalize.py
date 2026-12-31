#!/usr/bin/env python3
"""Produce a private nested-device preset from immutable physical-pixel geometry.

The upstream PanelSettings service divides values by KScreen output scale. A
nested KWin may report scale=1 while its parent DSI uses a fractional scale.
Use the actual measured scales; never use rounded Qt Screen.devicePixelRatio.
No filesystem writes. The caller decides whether to stage stdout privately.
"""
import argparse
from decimal import Decimal, InvalidOperation
import pathlib
import re

KEYS={'statusBarHeight','navigationPanelHeight','centerSpacing','leftPadding','rightPadding'}

def number(s):
    try: value=Decimal(str(s))
    except InvalidOperation as exc: raise ValueError('invalid scale') from exc
    if not value.is_finite() or not Decimal('0.5')<=value<=Decimal('5'):
        raise ValueError('scale outside supported range 0.5..5')
    return value

def normalize(text: str, parent_scale: str, kscreen_scale: str, nested: bool) -> str:
    parent, child=number(parent_scale), number(kscreen_scale)
    if not nested:
        if parent!=child:
            raise ValueError('native mode: scale mismatch must be diagnosed, not normalized')
        return text
    ratio=child/parent
    lines=[]; panel_group=False
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith('['): panel_group=bool(re.fullmatch(r'\s*\[Panels\](?:\[(?:Top|Right|Bottom|Left)\])?\s*',line))
        m=re.fullmatch(r'(\s*)([a-zA-Z]+)(\s*=\s*)([0-9]+(?:\.[0-9]+)?)([^\S\n]*(?:#.*)?)(\n?)',line) if panel_group else None
        if m and m[2] in KEYS:
            value=(Decimal(m[4])*ratio).quantize(Decimal('0.001'))
            converted=format(value.normalize(),'f')
            lines.append(m[1]+m[2]+m[3]+converted+m[5]+m[6]);continue
        lines.append(line)
    return ''.join(lines)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('physical_preset',type=pathlib.Path);p.add_argument('--parent-scale',required=True);p.add_argument('--kscreen-scale',required=True)
    p.add_argument('--nested',action='store_true')
    a=p.parse_args()
    try: print(normalize(a.physical_preset.read_text(),a.parent_scale,a.kscreen_scale,a.nested),end='')
    except ValueError as e: p.error(str(e))
if __name__=='__main__': main()
