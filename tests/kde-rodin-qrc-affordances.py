#!/usr/bin/env python3
"""Run the real expressions from the patched upstream QML under Qt Quick."""
from pathlib import Path
import argparse,os,re,subprocess as sp,tempfile
a=argparse.ArgumentParser();a.add_argument('src',type=Path); a=a.parse_args()
base=a.src/'components/mobileshell/qml'
grid=base/'actiondrawer/private/QuickSettings.qml';tile=base/'actiondrawer/private/QuickSettingsMinimizedDelegate.qml';bar=base/'statusbar/StatusBar.qml'
def expr(file,key):
    return re.search(r'\b'+key+r': (.+)',file.read_text())[1]
rows=[f'readonly property real {n}: '+expr(bar,n).replace('root.width','panelWidth').replace('control.leftPadding','leftPad').replace('root.cutout','gap').replace('indicators.implicitWidth','indWidth').replace('root.elementSpacing','4') for n in ['centerX','leftAvailable','rightAvailable']]
rows+=[f'readonly property real cells: '+expr(grid,'minimizedColumns'),f'readonly property real cellW: '+expr(grid,'minimizedColumnWidth').replace('minimizedColumns','cells')]
assert 'fallback: "preferences-system"' in tile.read_text() and 'text: root.text' in tile.read_text()
assert 'Screen.name === handset.internalOutput' in bar.read_text() and 'property string internalOutput: ""' in bar.read_text()
env={**os.environ,'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software'}
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    for f in (grid,tile,bar):
        sp.run(['/usr/lib/qt6/qmlcachegen','--only-bytecode','-o',str(d/(f.name+'c')),str(f)],check=True)
    (d/'tst_handset.qml').write_text('''import QtQuick
import QtTest
TestCase {
    name:"RodinMobileAffordances"
    Component { id:model; Item {
        property real panelWidth:390
        property real leftPad:18
        property real rightPad:18
        property real gap:25
        property real indWidth:110
'''+ '\n'.join(rows)+'''
    }}
    function test_sides_data(){return [
        {tag:"rodin",w:390,l:18,r:18,g:25},{tag:"asymmetric",w:406,l:30,r:12,g:26},
        {tag:"488logical",w:488,l:22.4,r:22.4,g:31.2},{tag:"external-no-gap",w:1024,l:12,r:12,g:0},
        {tag:"narrow",w:320,l:8,r:12,g:25},{tag:"landscape-no-gap",w:867,l:6,r:6,g:0}
    ]}
    function test_sides(data){
        let o=createTemporaryObject(model,this,{width:data.w-data.l-data.r,panelWidth:data.w,leftPad:data.l,rightPad:data.r,gap:data.g})
        verify(o);verify(o.cells>=1 && o.cells<=6)
        verify(o.cellW-4 >=48)
        if(data.g>0) {
            fuzzyCompare(data.l+o.leftAvailable,data.w/2-data.g/2,0.00001)
            fuzzyCompare(data.w-data.r-o.rightAvailable,data.w/2+data.g/2,0.00001)
        } else { compare(o.rightAvailable,o.width);compare(o.leftAvailable,o.width-o.indWidth-4) }
    }
}
''')
    sp.run(['/usr/lib/qt6/bin/qmltestrunner','-input',str(d)],env=env,check=True,timeout=20)
