#!/usr/bin/env python3
"""Accept only private native readback, with both test layers and a matching capture SHA."""
import argparse,base64,hashlib,io,re
from pathlib import Path
from PIL import Image
def verify(data):
    native='kernel=6.6.166-' in data and 'machine=aarch64' in data
    if not native or 'wl_compositor_roundtrip=1' not in data or 'GL_READBACK_MATCH:' not in data:
        raise ValueError('not a native rendered result')
    (h,)=re.findall(r'^FRAME_SHA256=([0-9a-f]{64})$',data,re.M)
    (b64,)=re.findall(r'^FRAME_PPM_B64=([A-Za-z0-9+/=]+)$',data,re.M)
    raw=base64.b64decode(b64,validate=True);head=b'P6\n240 400\n255\n'
    if hashlib.sha256(raw).hexdigest()!=h or not raw.startswith(head) or len(raw)!=len(head)+288000:raise ValueError('invalid raw frame')
    im=Image.open(io.BytesIO(raw));im.load()
    if im.format!='PPM' or im.mode!='RGB' or im.size!=(240,400):raise ValueError('bad image')
    count={tuple(k):v for v,k in im.getcolors(96000)}
    blue=sum(q for (r,g,b),q in count.items() if b>70 and g>40 and r<70)
    warm=sum(q for (r,g,b),q in count.items() if r>200 and g>140 and b<110)
    if blue<2000 or warm<1200:raise ValueError('no test layers')
    return im,(h,blue,warm)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('receipt',type=Path);ap.add_argument('png',type=Path)
    a=ap.parse_args();im,measured=verify(a.receipt.read_text())
    if a.png.exists():raise ValueError('refusing to overwrite image')
    im.save(a.png,format='PNG')
    if Image.open(a.png).tobytes()!=im.tobytes():raise ValueError('not pixel exact')
    print('PASS: observed PPM SHA=%s, cool pixels=%d, warm pixels=%d; PNG lossless'%measured)
