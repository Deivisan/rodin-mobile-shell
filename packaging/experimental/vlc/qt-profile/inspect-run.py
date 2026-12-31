#!/usr/bin/env python3
"""Classify a single new VLC-Rodin acceptance log, never display or play media."""
import hashlib,json,re,sys
from pathlib import Path
PULSE_SHA="2626d1d4716911513dc87e92ec813d2b2a0024d352e5b0d16b15a40a701e03fb"
EXPECTED={"interface":"qt","vout window":"rodin_xdg_stable","vout display":"rodin_wl_shm","video decoder":"avcodec"}

def classify(text, clip_sha):
    found={k:set() for k in EXPECTED}
    for cap,mod in re.findall(r'using (interface|vout window|vout display|video decoder) module "([A-Za-z0-9_-]+)"',text):
        found[cap].add(mod)
    # Other interface modules (hotkeys, logger) are normal. Only the selected
    # vout/decoder must be unambiguous; this is still not proof of an image.
    exact={k:(v in found[k] if k=="interface" else found[k]=={v}) for k,v in EXPECTED.items()}
    wrong=[k for k,v in found.items() if k!="interface" and v and not exact[k]]
    missing=[k for k in EXPECTED if not exact[k] and k not in wrong]
    order="wrong_or_multiple_backend" if wrong else "missing_backend" if missing else "expected_backend_lines"
    return dict(known_h264_aac_sample=clip_sha==PULSE_SHA,backend_lines=order,
                expected=exact,wrong=wrong,missing=missing,
                physical_scanout=None,audio=None,controls=None,hardware_decode=None)

def main():
    if len(sys.argv)!=3:raise SystemExit("usage: inspect-run.py SINGLE_NEW_VLC_LOG EXACT_LAB_MP4")
    log,clip=map(Path,sys.argv[1:])
    if any(not p.is_file() or p.is_symlink() or p.stat().st_size>8*1024*1024 for p in (log,clip)):
        raise SystemExit("local regular bounded files required")
    report=classify(log.read_text(errors="replace"),hashlib.sha256(clip.read_bytes()).hexdigest())
    print(json.dumps(report));return 0 if report["known_h264_aac_sample"] and report["backend_lines"]=="expected_backend_lines" else 3
if __name__=="__main__":raise SystemExit(main())
