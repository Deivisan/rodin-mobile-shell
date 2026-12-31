#!/usr/bin/env python3
"""Assemble/verify the pinned experimental Rodin nested Plasma profile offline.

No device, mount, install, network or system config operation. The large EROFS
is hardlinked by default (same filesystem), not rebuilt or duplicated. A fresh
SHA check is mandatory after moving it and before any physical use.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

REPO=Path(__file__).resolve().parents[1]
LOCK=REPO/'configs/plasma-rodin-profile/profile.lock.json'


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def checked(path, expected, size=None):
    path=Path(path)
    if not path.is_file() or (size is not None and path.stat().st_size!=size) or digest(path)!=expected:
        raise ValueError(f'pinned artifact/ABI mismatch: {path.name}')
    return path


def lock_from(path):
    lock=json.loads(Path(path).read_text()); assert lock['schema']==1 and lock['architecture']=='aarch64'
    return lock


def verify(root, usr=None, mesa=None):
    root=Path(root); lock=lock_from(root/'profile.lock.json')
    for name, meta in lock['artifacts'].items(): checked(root/name,meta['sha256'],meta.get('bytes'))
    seen=set()
    for line in (root/'SHA256SUMS').read_text().splitlines():
        h, rel=line.split('  ',1); q=Path(rel)
        if q.is_absolute() or '..' in q.parts or rel in seen or not q.parts: raise ValueError('unsafe/duplicate manifest path')
        seen.add(rel);checked(root/q,h)
    expected={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f.name!='SHA256SUMS'}
    if seen!=expected: raise ValueError('profile contains unexpected or missing files')
    for prefix, group in ((usr,'baseline_usr'),(mesa,'mesa_kbase_lib')):
        if prefix is not None:
            for name,h in lock[group].items(): checked(Path(prefix)/name,h)
    return len(seen)


def assemble(a):
    repo=REPO; lock=lock_from(LOCK); meta=lock['artifacts']
    output=a.output.resolve()
    if output.exists(): raise ValueError('output already exists; no overwrite')
    if not output.parent.is_dir(): raise ValueError('create output parent first')
    sources={
        'runtime.erofs':a.runtime,
        'candidate/usr/bin/kwin_wayland':a.kwin_candidate/'usr/bin/kwin_wayland',
        'candidate/usr/lib/libkwin.so.6.8.4':a.kwin_candidate/'usr/lib/libkwin.so.6.8.4',
        'bin/xdg-dbus-proxy':a.nm_proxy,
    }
    for name,f in sources.items(): checked(f,meta[name]['sha256'],meta[name].get('bytes'))
    baseline=checked(a.recents_base,lock['provenance']['recents_baseline_sha256']).read_text()
    patch=(repo/'patches/plasma-mobile/0002-recents-qt-default-argument-compat.patch').read_text().splitlines()
    original=[l[1:] for l in patch if l.startswith('-') and not l.startswith('---')]
    replacement=[l[1:] for l in patch if l.startswith('+') and not l.startswith('+++')]
    assert len(original)==len(replacement)==1 and baseline.count(original[0])==1
    recents=baseline.replace(original[0],replacement[0])
    if hashlib.sha256(recents.encode()).hexdigest()!=meta['overlays/TaskList.qml']['sha256']: raise ValueError('Recents patch mismatch')
    # Same-volume temporary directory + atomic rename. No partial public profile.
    stage=Path(tempfile.mkdtemp(prefix='.plasma-profile-',dir=output.parent))
    try:
        for name,f in sources.items():
            target=stage/name; target.parent.mkdir(parents=True,exist_ok=True)
            if name=='runtime.erofs' and not a.copy_runtime:
                os.link(Path(f).resolve(),target) # no modification of original hardlink
            else: shutil.copy2(f,target)
        target=stage/'overlays/TaskList.qml';target.parent.mkdir(exist_ok=True);target.write_text(recents)
        for child in (repo/'configs/plasma-rodin-profile').iterdir():
            if child.is_file():
                dest=stage/('profile.lock.json' if child.name=='profile.lock.json' else 'config/'+child.name)
                dest.parent.mkdir(exist_ok=True);shutil.copy2(child,dest)
        extras=(
          'configs/plasma-mobile-device-presets/xiaomi,rodin.conf',
          'tools/plasma-device-preset-normalize.py','tools/plasma-nm-readonly-proxy.sh',
          'tools/plasma-private-activation-env.sh','tools/plasma-rodin-profile-assemble.py',
          'tools/plasma-rodin-profile-session.sh','tools/plasma-rodin-profile-child.sh',
          'tools/plasma-nm-active-profiles.py',
          'patches/plasma-mobile/0002-recents-qt-default-argument-compat.patch',
          'patches/plasma-mobile/0003-actiondrawer-self-enum-compat.patch',
        )
        for name in extras:
            dest=stage/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(repo/name,dest)
        files=sorted(f for f in stage.rglob('*') if f.is_file())
        (stage/'SHA256SUMS').write_text(''.join(f'{digest(f)}  {f.relative_to(stage)}\n' for f in files))
        count=verify(stage); stage.rename(output)
        print(f'PASS: ready local profile, {count} pinned/verified files; runtime {"copied" if a.copy_runtime else "hardlinked"}; no install')
    except BaseException:
        shutil.rmtree(stage);raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    c=sub.add_parser('assemble')
    for name in ('runtime','kwin-candidate','recents-base','nm-proxy','output'):c.add_argument('--'+name,required=True,type=Path)
    c.add_argument('--copy-runtime',action='store_true',help='explicitly duplicate EROFS for a different filesystem')
    v=sub.add_parser('verify');v.add_argument('bundle',type=Path);v.add_argument('--baseline-usr',type=Path);v.add_argument('--mesa-lib',type=Path)
    a=p.parse_args()
    try:
        if a.cmd=='assemble':assemble(a)
        else:print(f'PASS: {verify(a.bundle,a.baseline_usr,a.mesa_lib)} bundle files and all supplied ABI/Mesa pins')
    except (OSError,ValueError) as e:p.error(str(e))
if __name__=='__main__':main()
