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
import subprocess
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


def prepare_folio_home(target, stage, lock):
    lm=lock['folio_home_layout']
    baseline=checked(target/lm['path'],lm['baseline'])
    data=baseline.read_bytes()+b'\n'+(stage/'config/folio-home-seed.js').read_bytes()
    if hashlib.sha256(data).hexdigest()!=lm['patched']:
        raise ValueError('pinned Folio first-use layout mismatch')
    output_layout=stage/'kde-overlays'/lm['path']
    output_layout.parent.mkdir(parents=True,exist_ok=True)
    with output_layout.open('xb') as f:
        f.write(data)
    (stage/'config/kde-rodin-folio-home.enabled').write_text('first-use-only\n')


def lock_from(path):
    lock=json.loads(Path(path).read_text()); assert lock['schema']==1 and lock['architecture']=='aarch64'
    return lock


def verify(root, usr=None, mesa=None):
    root=Path(root); lock=lock_from(root/'profile.lock.json')
    for name, meta in lock['artifacts'].items(): checked(root/name,meta['sha256'],meta.get('bytes'))
    if (root/'config/kde-rodin.enabled').exists():
        handset=(root/'config/kde-rodin-qrc-handset.enabled').exists()
        pins=lock['kde_rodin']['handset_qrc']['files'] if handset else lock['kde_rodin']['qrc_overlay']
        if handset:
            receipt=json.loads((root/'kde-rodin-handset-abi.json').read_text())
            module='usr/lib/qt6/qml/org/kde/plasma/private/mobileshell/libmobileshellplugin.so'
            if receipt.get('result')!='PASS' or receipt.get('candidate',{}).get('sha256')!=pins[module]:
                raise ValueError('missing matching full handset ABI receipt')
        for name,h in pins.items(): checked(root/'qrc'/name,h)
        if 'battery_tile' in lock['kde_rodin']:
            bm=lock['kde_rodin']['battery_tile']; checked(root/'kde-overlays'/bm['path'],bm['patched'])
        if (root/'config/kde-rodin-folio-home.enabled').exists():
            lm=lock['folio_home_layout']; checked(root/'kde-overlays'/lm['path'],lm['patched'])
        if not (root/'locales/pt_BR.utf8/LC_CTYPE').is_file(): raise ValueError('missing pt_BR locale')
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
    if a.handset_qrc and a.kde_rodin_qrc is None: raise ValueError('--handset-qrc requires --kde-rodin-qrc and the target baseline')
    output=a.output.resolve()
    if a.konsole_source is not None and a.kde_rodin_qrc is None:
        raise ValueError('Konsole chrome is only for the private KDE-Rodin variant')
    if output.exists(): raise ValueError('output already exists; no overwrite')
    if not output.parent.is_dir(): raise ValueError('create output parent first')
    sources={
        'runtime.erofs':a.runtime,
        'candidate/usr/bin/kwin_wayland':a.kwin_candidate/'usr/bin/kwin_wayland',
        'candidate/usr/lib/libkwin.so.6.8.4':a.kwin_candidate/'usr/lib/libkwin.so.6.8.4',
        'bin/xdg-dbus-proxy':a.nm_proxy,
    }
    if a.folio_home and a.kde_rodin_qrc is None: raise ValueError('--folio-home requires private KDE-Rodin')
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
          'tools/plasma-private-wayland.py',
          'tools/plasma-rodin-profile-session.sh','tools/plasma-rodin-profile-child.sh',
          'tools/plasma-vlc-xdg.py',
          'packaging/experimental/vlc/qt-profile/vlc-rodin',
          'packaging/experimental/vlc/qt-profile/vlc.desktop',
          'tools/plasma-nm-active-profiles.py','tools/kde-rodin-seed.py','tools/kde-rodin-konsole-chrome.py',
          'patches/plasma-mobile/0002-recents-qt-default-argument-compat.patch',
          'patches/plasma-mobile/0003-actiondrawer-self-enum-compat.patch',
        )
        extras += ('tools/kde-rodin-theme.py',)
        for name in extras:
            dest=stage/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(repo/name,dest)
        if a.kde_rodin_qrc is not None:
            if a.target_rootfs is None: raise ValueError('KDE-Rodin requires --target-rootfs for matching ARM64 locale')
            pins=lock['kde_rodin']['qrc_overlay']
            if a.handset_qrc:
                # Do not inherit the four-file plugin's ABI PASS. The new ELF
                # adds a strong Qt_6 import. Validate the full dependency graph.
                cmd=['python3',str(repo/'tools/plasma-actiondrawer-abi.py'),'--handset',str(a.target_rootfs),str(a.kde_rodin_qrc)]
                run=subprocess.run(cmd,stdout=subprocess.PIPE,text=True,timeout=240)
                if run.returncode: raise ValueError('handset ABI gate: '+run.stdout.strip())
                (stage/'kde-rodin-handset-abi.json').write_text(run.stdout)
                (stage/'config/kde-rodin-qrc-handset.enabled').write_text('52924837511\n')
                pins=lock['kde_rodin']['handset_qrc']['files']
            for rel,h in pins.items():
                src=checked(a.kde_rodin_qrc/rel,h)
                dst=stage/'qrc'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
            # Compile ONLY locale data on the build host with the target libc and localedef.
            # The Rodin does not need a compiler, writable /usr or locale-gen.
            target=a.target_rootfs.resolve();checked(target/'usr/bin/localedef',lock['kde_rodin']['localedef_sha256'])
            bm=lock['kde_rodin']['battery_tile']
            battery=checked(target/bm['path'],bm['baseline']); dest=stage/'kde-overlays'/bm['path'];dest.parent.mkdir(parents=True)
            with (repo/'patches/plasma-mobile/0004-quicksetting-battery-unknown.patch').open('rb') as diff:
                subprocess.run(['patch','--quiet','--batch','--fuzz=0','-o',str(dest),str(battery)],stdin=diff,check=True)
            checked(dest,bm['patched'])
            if a.folio_home:
                prepare_folio_home(target,stage,lock)
            if not (target/'usr/share/plasma/keyboard/layouts/pt_BR/main.qml').is_file(): raise ValueError('missing pt_BR keyboard')
            loc=stage/'locales/pt_BR.utf8';loc.mkdir(parents=True)
            cmd=['bwrap','--unshare-all','--ro-bind',str(target),'/','--proc','/proc','--dev','/dev','--tmpfs','/tmp',
                 '--bind',str(loc.parent),'/tmp/locales','--clearenv','--setenv','PATH','/usr/bin']
            subprocess.run(cmd+['--','/usr/bin/localedef','--no-archive','-i','pt_BR','-f','UTF-8','/tmp/locales/pt_BR.utf8'],check=True,timeout=120)
            cm=subprocess.check_output(cmd+['--setenv','LOCPATH','/tmp/locales','--setenv','LC_ALL','pt_BR.UTF-8','--','/usr/bin/locale','charmap'],text=True,timeout=15)
            if cm.strip()!='UTF-8': raise ValueError('target locale failed charmap')
            if a.konsole_source is not None:
                subprocess.run(['python3', str(repo/'tools/kde-rodin-konsole-chrome.py'),
                                str(a.konsole_source), str(stage/'config/konsole-rodin-chrome')], check=True)
            (stage/'config/kde-rodin.enabled').write_text('KDE-Rodin\n')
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
    c.add_argument('--folio-home',action='store_true',help='Seed first-use Folio from real curated apps, exact private layout only')
    for name in ('runtime','kwin-candidate','recents-base','nm-proxy','output'):c.add_argument('--'+name,required=True,type=Path)
    c.add_argument('--kde-rodin-qrc',type=Path,help='Build KDE-Rodin flavor using the pinned CI overlay (four-file default or seven-file handset opt-in)')
    c.add_argument('--handset-qrc',action='store_true',help='Opt into the seven-file run 52924837511; requires the full matching baseline for ABI closure')
    c.add_argument('--target-rootfs',type=Path,help='Existing build host ARM64 root with target localedef (requires binfmt on x86)')
    c.add_argument('--konsole-source',type=Path,help='Optional existing Konsole 26.12.0 source: prebuild private minimal XMLGUI toolbars offline')
    c.add_argument('--copy-runtime',action='store_true',help='explicitly duplicate EROFS for a different filesystem')
    v=sub.add_parser('verify');v.add_argument('bundle',type=Path);v.add_argument('--baseline-usr',type=Path);v.add_argument('--mesa-lib',type=Path)
    a=p.parse_args()
    try:
        if a.cmd=='assemble':assemble(a)
        else:print(f'PASS: {verify(a.bundle,a.baseline_usr,a.mesa_lib)} bundle files and all supplied ABI/Mesa pins')
    except (OSError,ValueError,subprocess.SubprocessError) as e:p.error(str(e))
if __name__=='__main__':main()
