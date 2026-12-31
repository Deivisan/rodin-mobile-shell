#!/usr/bin/env python3
"""Offline geometry invariants only. This does not assert live panel or QML layout."""
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
import configparser
import math

P = Path(__file__).resolve().parents[2]/'configs/plasma-mobile-device-presets/xiaomi,rodin.conf'
config = configparser.ConfigParser()
config.read(P)
top = config['Panels][Top']
W,H = 1220,2712
hole=(571,0,649,102) # half-open envelope from native-orientation Android overlay.
assert int(top['statusbarheight'])==102
assert int(top['navigationpanelheight'])==102
assert int(top['centerspacing'])==hole[2]-hole[0]==78
assert int(top['leftpadding'])==int(top['rightpadding'])==56

D=Decimal
for scale in map(D,['1.5','2.5','3.0','3.0625','3.125']):
    # 3.0625 is Android density 490 / 160; not a proposed fractional-scale value.
    width,height=D(W)/scale,D(H)/scale
    safe_h=D(hole[3])/scale
    safe_center=D(hole[2]-hole[0])/scale
    assert safe_h*scale==D(hole[3]) or abs(safe_h*scale-D(hole[3]))<D('1e-20')
    assert abs(safe_center*scale-D(78))<D('1e-20')
    outward=int(safe_h.to_integral_value(rounding=ROUND_CEILING))
    assert D(outward)*scale>=D(102)
    half=(D(W)-D(78))/2-D(56)
    assert half>0
    print(f'scale {scale:5.4g}: viewport={width:.2f}x{height:.2f} logical; status height={safe_h:.2f}; center={safe_center:.2f}; outward status={outward}; 48 logical={D(48)*scale:.1f}px')

# Rotation transforms of the conservative rectangular envelope, not the actual camera shape.
def rot90(r):
    x0,y0,x1,y1=r
    return (H-y1,x0,H-y0,x1)
def rot270(r):
    x0,y0,x1,y1=r
    return (y0,W-x1,y1,W-x0)
def rot180(r):
    x0,y0,x1,y1=r
    return (W-x1,H-y1,W-x0,H-y0)
assert rot90(hole)==(2610,571,2712,649)
assert rot270(hole)==(0,571,102,649)
assert rot180(hole)==(571,2610,649,2712)
assert math.isclose(math.hypot(W,H)/6.67,445.84,rel_tol=0.001)
print('PASS: source envelope, physical-to-logical conversion and rotation. No UI or device test.')
