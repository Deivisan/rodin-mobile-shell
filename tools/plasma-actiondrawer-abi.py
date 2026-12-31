#!/usr/bin/env python3
"""Static ABI/QRC admission of CI-built mobileshell module against exact Rodin stage.

Does not run ARM64 binaries, mount any image, or install a package. It reuses the
ELF parser from the validated KWin tool, checks dependency closure/versioned strong
imports and QML module shape. Native QRC runtime remains a separate gate.
"""
import argparse
from collections import deque
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

here=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('kwinabi',here/'kwin-candidate-abi.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
elf=m.elf; require=m.require
MODULE=Path('usr/lib/qt6/qml/org/kde/plasma/private/mobileshell')
PLUGIN='libmobileshellplugin.so'
BASE_SHA='147eafb5d1ae37dfef3b07f7a5252f43ad2afe61625559e283fb3462051e026f'
QML_CHANGED={'ActionDrawer.qml','actiondrawer/private/ContentContainer.qml','actiondrawer/private/NotificationDrawer.qml'}


HANDSET_QML={'StatusBar.qml','actiondrawer/private/QuickSettings.qml','actiondrawer/private/QuickSettingsMinimizedDelegate.qml'}

def handset_preflight(cand):
    lock=json.loads((here.parent/'configs/plasma-rodin-profile/profile.lock.json').read_text())['kde_rodin']['handset_qrc']
    names={str(MODULE / n) for n in QML_CHANGED|HANDSET_QML|{PLUGIN}}
    require(names==set(lock['files']), 'invalid handset file allowlist')
    for rel,pin in lock['files'].items():
        path=(cand/rel).resolve()
        require(path.is_relative_to(cand) and path.is_file(), 'missing/outside candidate: '+rel)
        require(hashlib.sha256(path.read_bytes()).hexdigest()==pin,'handset file drift: '+rel)
    plugin=elf(cand/MODULE/PLUGIN)
    return {'result':'PINNED_CANDIDATE_ONLY','abi':'NOT_TESTED','dsi':'NOT_TESTED',
            'run_id':lock['run_id'],'artifact_id':lock['artifact_id'],'verified_files':len(names),
            'candidate_sha256':plugin['sha256'],'build_id':plugin['build_id'],'strong_imports':len(plugin['imports'])}

def validate(base, cand, handset=False):
    if handset: handset_preflight(cand)
    olddir,newdir=base/MODULE,cand/MODULE
    a=elf(olddir/PLUGIN);b=elf(newdir/PLUGIN)
    require(a['sha256']==BASE_SHA,'known physical baseline plugin drift')
    for key in ('DT_NEEDED','SONAME','searchpaths'):
        require(a[key]==b[key],'module ELF '+key+' drift')
    missing=a['provides']-b['provides'];require(not missing,'module public exports removed: '+str(sorted(missing)[:12]))
    require(a['sha256']!=b['sha256'],'module unchanged')
    oldfiles={str(f.relative_to(olddir)) for f in olddir.rglob('*') if f.is_file()}
    newfiles={str(f.relative_to(newdir)) for f in newdir.rglob('*') if f.is_file()}
    # CI built only this one QRC module, not its adjacent plugin submodules.
    nested={'dpmsplugin','hapticsplugin','quicksettingsplugin','raiselockscreenplugin','rotationplugin','screenbrightnessplugin','shellsettingsplugin','state','taskswitcherplugin','wallpaperimageplugin','waydroidintegrationplugin','windowplugin'}
    require(newfiles<=oldfiles and all(x.split('/')[0] in nested for x in oldfiles-newfiles),'module file set drift: '+str(sorted(oldfiles^newfiles)[:12]))
    changed={name for name in newfiles if hashlib.sha256((olddir/name).read_bytes()).digest()!=hashlib.sha256((newdir/name).read_bytes()).digest()}
    required_changes=QML_CHANGED|HANDSET_QML if handset else QML_CHANGED
    require(required_changes<=changed and changed<=(required_changes|{PLUGIN,'mobileshellplugin.qmltypes','qmldir'}),'unexpected module file data drift: '+str(sorted(changed)))
    for name in QML_CHANGED:
        t=(newdir/name).read_text();require('portraitModeActive' in t and 'MobileShell.ActionDrawer.Portrait' not in t and 'MobileShell.ActionDrawer.Landscape' not in t,'source marker mismatch '+name)
    require('prefer :/org/kde/plasma/private/mobileshell/' in (newdir/'qmldir').read_text(),'QRC prefer removed')
    raw=(newdir/PLUGIN).read_bytes()
    for qml in (b'ActionDrawer_qml',b'ContentContainer_qml',b'NotificationDrawer_qml'):
        require(qml in raw,'missing qmlcache generated marker '+str(qml))
    def resolve(info,origin):
        dirs=[]
        for group in info['searchpaths']:
            for item in group.split(':'):
                if item=='$ORIGIN' or item.startswith('$ORIGIN/'):
                    path=(origin/item[7:].lstrip('/')).resolve();require(path.is_relative_to(base),'dependency path escaped baseline');dirs.append(path)
                elif item=='/usr/lib' or item.startswith('/usr/lib/'):
                    dirs.append((base/item.lstrip('/')).resolve())
                else:raise ValueError('unsupported dependency path '+item)
        for n in info['DT_NEEDED']:
            require('/' not in n and n not in ('.','..'),'invalid DT_NEEDED '+n)
            for loc in dirs+[base/'usr/lib']:
                p=(loc/n).resolve()
                if p.is_relative_to(base) and p.is_file():yield n,p;break
            else:raise ValueError('unresolved baseline dependency '+n)
    deps={};supplies=set(b['provides']);q=deque(resolve(b,olddir))
    while q:
        n,p=q.popleft()
        if n in deps:
            require(deps[n]==p,'ambiguous library '+n);continue
        deps[n]=p;row=elf(p);supplies|=row['provides'];q.extend(resolve(row,p.parent))
    missing=b['imports']-supplies;require(not missing,'unresolved strong/versioned imports: '+str(sorted(missing)[:12]))
    def summary(x):return {k:x[k] for k in ('sha256','build_id','DT_NEEDED','SONAME','searchpaths')}
    return {'result':'PASS','scope':'offline exact module ABI + generated QRC markers; native loading/gesture NOT_TESTED','baseline':summary(a),'candidate':summary(b),'baseline_module_tree_count':len(oldfiles),'candidate_module_file_count':len(newfiles),'adjacent_plugin_files_preserved':len(oldfiles-newfiles),'changed_files':sorted(changed),'dependency_closure':len(deps),'strong_imports_resolved':len(b['imports']),'baseline_exports_retained':len(a['provides'])}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--handset',action='store_true',help='Admit the separate, pinned seven-file handset candidate, including all baseline dependencies')
 p.add_argument('--candidate-only',type=Path,metavar='CANDIDATE',help='Inspect pinned handset artifact alone; never certifies ABI or display')
 p.add_argument('baseline_root',type=Path,nargs='?');p.add_argument('candidate_root',type=Path,nargs='?');a=p.parse_args()
 try:
    if a.candidate_only:
        if a.baseline_root or a.candidate_root or a.handset: p.error('--candidate-only accepts only its candidate path')
        result=handset_preflight(a.candidate_only.resolve())
    else:
        if not a.baseline_root or not a.candidate_root: p.error('full admission requires baseline_root and candidate_root')
        result=validate(a.baseline_root.resolve(),a.candidate_root.resolve(),a.handset)
    print(json.dumps(result,indent=2))
 except (OSError,ValueError,subprocess.SubprocessError) as e: print(json.dumps({'result':'BLOCKED','reason':str(e)}));raise SystemExit(2)
