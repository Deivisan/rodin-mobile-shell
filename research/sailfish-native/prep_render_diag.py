#!/usr/bin/env python3
"""Build a local input pattern + open software renderer for the upstream Lipstick example."""
import subprocess,sys
from pathlib import Path
from validate import checked, check_repo,verify_signature,MANIFEST
from resolve_lipstick import eligible
import gzip,json,xml.etree.ElementTree as ET
md,cache,out=map(Path,sys.argv[1:]);cfg=json.loads(MANIFEST.read_text())['repos']['core'];check_repo(md,'core',cfg);verify_signature(md,cfg)
catalog=list(ET.fromstring(gzip.decompress(checked(md/'core-primary.gz',cfg['primary_sha256']))))
for name,want in [('qt5-plugin-platform-minimalegl','cd235b7eb2eaa5a1ecc134f2dad6df63d0a9b7f612e526af95d42b6aaf00129f'),('mesa-llvmpipe-dri-swrast-driver','6843b287a2ce755d475e8f929e91abd1a3af504ce934945a0951d2985110d802')]:
    p,=[p for p in catalog if p.findtext('{*}name')==name];url=cfg['base_url']+'/'+p.find('{*}location').attrib['href']
    if not eligible(p) or p.findtext('{*}checksum')!=want:raise ValueError('unexpected '+name)
    rpm=cache/(name+'.rpm')
    if not rpm.exists():
        with rpm.open('xb') as f:subprocess.run(['curl','--proto','=https','--fail','--silent','--show-error','--max-time','60',url],stdout=f,check=True)
    checked(rpm,want)
    listing=subprocess.check_output(['bsdtar','-tvf',rpm],text=True)
    regular=[s.split()[-1] for s in listing.splitlines() if s.startswith('-')]
    if name.startswith('qt5'):src,=[s for s in regular if s.endswith('/libqminimalegl.so')];dst=out/'plugins/platforms/libqminimalegl.so'
    else:
        src='./usr/lib64/dri/swrast_dri.so';dst=out/'dri/swrast_dri.so'
    dst.parent.mkdir(exist_ok=True);contents=subprocess.check_output(['bsdtar','-xOf',rpm,src])
    if not contents.startswith(b'\x7fELF'):raise ValueError('missing ELF payload '+src)
    dst.write_bytes(contents)
# Source is LGPL upstream. Keep standard scene; substitute two test images only.
q=out/'simplecompositor.qml';s=q.read_text()
for n in (1,2):
    pattern=bytearray(b'P6\n128 128\n255\n');w=128;palette=((21,53,86),(42,173,188),(238,188,55),(244,247,240))
    for y in range(w):
        for x in range(w):
            if n==1: idx=((x//16)+(y//16))%2
            else: idx=2+(((x-64)**2+(y-64)**2)//280%2)
            pattern.extend(palette[idx])
    (out/f'fixture{n}.ppm').write_bytes(pattern)
    s=s.replace(f'/home/nemo/Pictures/Jolla/Jolla_0{n}.jpg',f'/sf/fixture{n}.ppm')
q.write_text(s)
# Test-only userspace proxy: request a real EGL pbuffer instead of a missing
# physical native window, then sample its actual pixels. No system driver changes.
subprocess.run(['aarch64-linux-gnu-gcc','-Wall','-Wextra','-Werror','-O2','-fPIC','-shared',Path(__file__).with_name('pbuffer_probe.c'),'-ldl','-o',out/'lib/librodin_test_pbuffer.so'],check=True)
