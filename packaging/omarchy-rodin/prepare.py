#!/usr/bin/env python3
"""Build an exact Omarchy-Rodin source overlay in a NEW directory; never modify the original or install."""
from pathlib import Path
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile
HERE=Path(__file__).resolve().parent
def render_catalog(template, catalog):
    marker = "/* RODIN_DAILY_IDS */ []"
    if template.count(marker) != 1 or not isinstance(catalog, list) or not catalog:
        raise ValueError("invalid catalog marker or groups")
    groups, seen = [], set()
    for group in catalog:
        if not isinstance(group, list) or not group:
            raise ValueError("empty catalog group")
        ids = []
        for name in group:
            if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.+-]*[.]desktop", name) or name in seen:
                raise ValueError("invalid or duplicate desktop filename")
            seen.add(name)
            ids.append(name.removesuffix(".desktop"))
        groups.append(ids)
    return template.replace(marker, json.dumps(groups, ensure_ascii=True, separators=(",", ":")))


def render_panel(template):
    marker = "/* RODIN_PANEL_PROFILE */ ({})"
    raw = (HERE / "panel-profile.json").read_bytes()
    # Same canonical profile as hardware/rodin at 4d753322. Fail on drift.
    if hashlib.sha256(raw).hexdigest() != "a29bc033583d0f7371403bc0397b879517e9394718bbf52bd1a281c6e85a7678" or template.count(marker) != 1:
        raise ValueError("invalid canonical panel profile or template")
    profile = json.loads(raw)
    fields = ("board", "panel_native_px", "cutout_envelope_xyxy_px")
    return template.replace(marker, "(" + json.dumps({k: profile[k] for k in fields}, separators=(",", ":")) + ")")


def build(upstream,out):
    source=upstream.resolve(strict=True); out=out.absolute()
    if out.exists() or out.is_symlink():raise ValueError("Destination already exists; choose a new profile")
    pin=json.loads((HERE/'sources.json').read_text())
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='.omarchy-rodin-') as tmp:
        stage=Path(tmp)/'stage';stage.mkdir()
        for name,hashes in pin['files'].items():
            p=(source/name).resolve(strict=True)
            if not p.is_relative_to(source):raise ValueError("Source escapes: "+name)
            b=p.read_bytes()
            if hashlib.sha256(b).hexdigest()!=hashes['upstream_sha256']:raise ValueError('Different upstream source: '+name)
            dest=stage/name; dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
        for patch in ('0001-mobile-profile.patch', '0002-voice-locale.patch', '0003-network-proof.patch', '0004-qt6-qml.patch', '0005-wifi-state.patch', '0006-catalog.patch', '0007-modal-fit.patch', '0008-panel-proof.patch', '0009-shade-status.patch', '0010-drawer-fit.patch', '0011-appearance-current.patch', '0012-fod-settings.patch', '0013-display-provider.patch', '0014-session-measurement.patch', '0015-about-provenance.patch', '0016-canonical-board.patch'):
            subprocess.run(['patch','--posix','--batch','--forward','--fuzz=0','-p1','-i',str(HERE/patch)],cwd=stage,check=True,stdout=subprocess.DEVNULL)
        shell=stage/'overlay/mobile/shell.qml'
        shell.write_text(render_panel(render_catalog(shell.read_text(),json.loads((HERE/'daily.json').read_text()))))
        for name, hashes in pin['files'].items():
            if hashlib.sha256((stage/name).read_bytes()).hexdigest()!=hashes['profile_sha256']:raise ValueError('Wrong patched source: '+name)
        shutil.copyfile(HERE/'rodin.lua',stage/'rodin.lua')
        shutil.copyfile(HERE/'daily.json',stage/'daily.json')
        shutil.copyfile(HERE/'seed-home.py',stage/'seed-home.py')
        for f in ('LICENSE-upstream.md','LICENSE-upstream-MIT.txt'):shutil.copyfile(HERE/f,stage/f)
        (stage/'receipt.json').write_text(json.dumps({'name':'Omarchy-Rodin','revision':pin['revision'],'files':{n:v['profile_sha256'] for n,v in pin['files'].items()},'scope':'source overlay; not standalone OS/compositor'},indent=2)+'\n')
        # Never replace a profile or an external symlink, including a concurrent writer.
        out.mkdir(exist_ok=False)
        for p in stage.iterdir():p.rename(out/p.name)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('upstream',type=Path,help='pinned Cube-Oakley/omarchy-mobile checkout');parser.add_argument('out',type=Path,help='new output directory for the overlay');args=parser.parse_args();build(args.upstream,args.out)
