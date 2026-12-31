#!/usr/bin/env python3
"""Source/Qt6 bytecode gate of the exact patched Plasma Mobile drawer.

Usage: plasma-actiondrawer-qrc.py /path/to/patched-plasma-mobile-source
This compiles the three affected QML files and exercises the extracted binding
with real Qt Quick types, not a complete mobileshell QRC/runtime proof.
"""
import argparse
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source',type=Path)
p.add_argument('--qmlcachegen',default='/usr/lib/qt6/qmlcachegen')
p.add_argument('--qmltestrunner',default='/usr/lib/qt6/bin/qmltestrunner')
a=p.parse_args(); base=a.source/'components/mobileshell/qml/actiondrawer'
files=(base/'ActionDrawer.qml',base/'private/ContentContainer.qml',base/'private/NotificationDrawer.qml')
texts=[x.read_text() for x in files]
assert all('MobileShell.ActionDrawer.Portrait' not in s and 'MobileShell.ActionDrawer.Landscape' not in s for s in texts)
assert sum(s.count('portraitModeActive') for s in texts[1:])==19, 'unexpected orientation branch count'
# Preserve actual enum values and defaults; no breakpoint or convergence override.
props=[]
for key in ('portraitMode','landscapeMode','mode','portraitModeActive'):
 line=next(x.strip() for x in texts[0].splitlines() if re.search(r'\bproperty\s+(?:int|bool) '+key+r'\s*:',x))
 props.append(line)
assert props[0].endswith(': 0') and props[1].endswith(': 1')
assert '(height > width && width <= largePortraitThreshold)' in props[2]
assert 'enum Mode {\n        Portrait = 0,\n        Landscape = 1' in texts[0]
assert 'Kirigami.Units.gridUnit * 35' in texts[0]
assert 'rodinHandsetPortrait' not in texts[0]
version=sp.check_output([a.qmlcachegen,'--version'],text=True,stderr=sp.STDOUT).strip();assert '6.' in version, version
with tempfile.TemporaryDirectory(prefix='rodin-drawer-qrc-gate-') as td:
 d=Path(td)
 for f in files:
  sp.run([a.qmlcachegen,'--only-bytecode','-o',str(d/(f.name+'.qmlc')),str(f)],check=True)
  assert (d/(f.name+'.qmlc')).stat().st_size>0
 fixture='''import QtQuick
import QtTest
TestCase {
    name: "DrawerOrientation"
    Component {
        id: drawer
        Item {
            readonly property real largePortraitThreshold: 630
            %s
        }
    }
    function test_geometry_data() {
        return [
            {tag:"Rodin 390x867", w:390,h:867,portrait:true},
            {tag:"Rodin 406x904", w:406,h:904,portrait:true},
            {tag:"Rodin 488x1084",w:488,h:1084,portrait:true},
            {tag:"limit",w:630,h:700,portrait:true},
            {tag:"wide portrait",w:631,h:800,portrait:false},
            {tag:"landscape",w:867,h:390,portrait:false},
            {tag:"square",w:630,h:630,portrait:false}
        ]
    }
    function test_geometry(data) {
        let obj=createTemporaryObject(drawer,this,{width:data.w,height:data.h})
        verify(obj)
        compare(obj.portraitModeActive,data.portrait)
        compare(obj.mode,data.portrait ? 0 : 1)
    }
    function test_external_mode_override() {
        let obj=createTemporaryObject(drawer,this,{width:390,height:867})
        compare(obj.mode,0)
        obj.mode=1;compare(obj.portraitModeActive,false)
        obj.mode=0;compare(obj.portraitModeActive,true)
    }
}
''' % '\n            '.join(props)
 (d/'tst_drawer.qml').write_text(fixture)
 env=os.environ.copy();env['QT_QPA_PLATFORM']='offscreen';env['QT_QUICK_BACKEND']='software'
 sp.run([a.qmltestrunner,'-input',str(d/'tst_drawer.qml')],env=env,check=True,timeout=15)
print('PASS: exact 3 QML bytecode files; 7 geometry cases + explicit mode override; full QRC native runtime remains pending')
