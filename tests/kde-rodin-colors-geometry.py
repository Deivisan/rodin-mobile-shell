#!/usr/bin/env python3
"""Exercise the actual pinned Colors accent widget and header with Qt6, not a mocked layout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PIN = '11d97cc50dbfdbaead5b41d2145e26e1e4735d6f'
FILES = {
    'AccentColorUI.qml': 'c62b614f1fa6da2a385b2c9bc2b0f6998ddf59bed3e7ef1860ddf1bd080367aa',
    'main.qml': 'e896d12081846dfe250309488a776d5f8fc6336cf9eb4ef744a6e7c9aa071ac2',
}

def header(text):
    # The exact inner ColumnLayout with AccentColorUI, SearchField and filter.
    off = text.index('AccentColorUI {')
    start = text.rindex('ColumnLayout {', 0, off)
    level = 0
    for pos in range(text.index('{', start), len(text)):
        if text[pos] == '{':
            level += 1
        if text[pos] == '}':
            level -= 1
            if not level:
                return text[start:pos+1]
    raise ValueError('unterminated header')

def frame(qml, src, tmp, width, height, mobile, accent):
    # Only replace the settings state/model and translations; keep all widget,
    # Flow, GridLayout/RowLayout, ComboBox and Kirigami SearchField geometry.
    accentSource=(src/'AccentColorUI.qml').read_text()
    for marker in ('customColorIndicator','customColorButton','colorPicker'):
        accentSource=accentSource.replace('id: '+marker,'id: '+marker+'; objectName: "'+marker+'"')
    accentSource=accentSource.replace('delegate: ColorRadioButton {','delegate: ColorRadioButton { objectName: "measuredSwatch"')
    (tmp/'AccentColorUI.qml').write_text(accentSource)
    content = header((src/'main.qml').read_text())
    content = content.replace('ColumnLayout {','ColumnLayout { id: headerContent; width: root.width-16; x:8; y:8', 1)
    content = content.replace('Private.KCM.AllSchemes','0').replace('Private.KCM.LightSchemes','1').replace('Private.KCM.DarkSchemes','2')
    content = content.replace('Layout.margins: Kirigami.Units.mediumSpacing','') # outer margin already represented
    content = content.replace('Kirigami.StyleHints.iconName: "view-filter"','') # unavailable in host Kirigami 6.13; Fusion has no such icon hint
    test = '''import QtQuick
import QtQuick.Controls as QtControls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
QtControls.ApplicationWindow {
 id: root
 width: WIDTH; height: HEIGHT; visible:true
 readonly property var accentColor: kcm.accentColor
 function i18nc(context,s) { return s; }
 Item { id:kcm; property color accentColor: INITIALCOLOR; property color lastUsedCustomAccentColor: INITIALCOLOR; property bool accentColorFromWallpaper:false }
 HEADER
 Timer {
  interval: 140; running:true
  onTriggered: {
   const output=root.contentItem;
   const combo=colourFlow.children[0];
   const flow=colourFlow.children[1];
   function rect(item) {
    const p=item.mapToItem(output,0,0);
    return [p.x,p.y,item.width,item.height];
   }
   const buttons=flow.children.filter(x=>x.objectName==="measuredSwatch");
   const custom=flow.children.find(x=>x.objectName==="customColorIndicator");
   const picker=custom.children.find(x=>x.objectName==="colorPicker");
   const customSwatch=custom.children.find(x=>x.objectName==="customColorButton");
   const before=buttons.map(rect);
   const controls=[rect(combo),rect(searchField),rect(filterCombo),...before,rect(picker)];
   if(customSwatch.visible) controls.push(rect(customSwatch));
   const modeBefore=combo.currentIndex;
   const customShown=customSwatch.visible;
   const minTargets=before.map(r=>Math.min(r[2],r[3]));
   // Check actual AbstractButton action, not a fabricated state write.
   buttons[2].click();
   const chosen=Qt.colorEqual(kcm.accentColor,"#e9643a") && !kcm.accentColorFromWallpaper;
   const within=controls.every(r=>r[0]>=-0.5 && r[1]>=-0.5 && r[0]+r[2]<=root.width+0.5 && r[1]+r[3]<=root.height+0.5);
   const separate=controls.every((a,i)=>controls.slice(i+1).every(b=>Math.min(a[0]+a[2],b[0]+b[2])-Math.max(a[0],b[0])<=0.5 || Math.min(a[1]+a[3],b[1]+b[3])-Math.max(a[1],b[1])<=0.5));
   console.log("RODIN_COLORS",JSON.stringify({width:root.width,height:root.height,mobile:Kirigami.Settings.isMobile,accent:INITIALCOLOR,mode:modeBefore,customSwatch:customShown,header:[headerContent.width,headerContent.height],combo:controls[0],search:controls[1],filter:controls[2],swatches:before,picker:controls[13],custom:customShown?controls[14]:null,minSwatch:Math.min(...minTargets),within:within,separate:separate,selected:chosen}));
   Qt.exit(0);
  }
 }
}'''.replace('WIDTH',str(width)).replace('HEIGHT',str(height)).replace('HEADER',content).replace('INITIALCOLOR',json.dumps(accent))
    f=tmp/'Measure.qml'; f.write_text(test)
    env={**os.environ,'HOME':str(tmp),'XDG_RUNTIME_DIR':str(tmp/'run'),'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software',
         'QT_QUICK_CONTROLS_STYLE':'Fusion','QT_QUICK_CONTROLS_MOBILE':'true' if mobile else 'false',
         'PLASMA_PLATFORM':'phone:handset' if mobile else 'desktop'}
    env.pop('QT_SCALE_FACTOR',None);env.pop('QT_FONT_DPI',None)
    try: p=subprocess.run([qml,str(f)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=4)
    except subprocess.TimeoutExpired as e: raise RuntimeError(e.stdout)
    m=re.search(r'RODIN_COLORS (\{.+\})',p.stdout)
    if p.returncode or not m or 'ReferenceError' in p.stdout or 'TypeError' in p.stdout or 'binding loop' in p.stdout.lower():
        raise RuntimeError(p.stdout)
    obj=json.loads(m[1])
    assert obj['mobile']==mobile and obj['selected'] and len(obj['swatches'])==10,obj
    return obj

def run(src,qml):
    with tempfile.TemporaryDirectory() as path:
        tmp=Path(path);(tmp/'run').mkdir(mode=0o700)
        before=tmp/'before/kcms/colors/ui';before.mkdir(parents=True)
        after=tmp/'after/kcms/colors/ui';after.mkdir(parents=True)
        for name,sha in FILES.items():
            file=src/name
            raw=file.read_bytes();assert hashlib.sha256(raw).hexdigest()==sha,(file,'wrong pin')
            (before/name).write_bytes(raw);(after/name).write_bytes(raw)
        with (ROOT/'patches/plasma-workspace/0001-colors-handset-touch-targets.patch').open() as patch:
            subprocess.run(['patch','--batch','--fuzz=0','-p1'],cwd=tmp/'after',stdin=patch,check=True,stdout=subprocess.DEVNULL)
        cases=[]
        for width,height,mobile in ((390,867,True),(444,986,True),(867,390,True),(1024,768,False)):
            for accent in ('#e93a9a','#123456'):
                a=frame(qml,before,tmp,width,height,mobile,accent)
                b=frame(qml,after,tmp,width,height,mobile,accent)
                if mobile:
                    assert a['minSwatch']<40,(a,'expected defect not reproduced')
                    assert b['within'] and b['separate'] and b['minSwatch']>=48,b
                    assert all(r[3]>=48 for r in (b['combo'],b['search'],b['filter'],b['picker'])),b
                    if accent=='#123456':
                        assert b['customSwatch'] and min(b['custom'][2:])>=48,b
                else:
                    assert a==b,(a,b)
                cases.append({'before':a,'after':b})
        version=subprocess.check_output([qml,'--version'],env={**os.environ,'QT_QPA_PLATFORM':'offscreen','XDG_RUNTIME_DIR':str(tmp/'run')},stderr=subprocess.STDOUT,text=True).strip()
        print(json.dumps({'scope':'host actual KCM QML controls with mock state; no ARM64/DPI/touch hardware','qt':version,'style':'Fusion','source':PIN,'cases':cases},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('upstream_ui',type=Path,help='pinned plasma-workspace/kcms/colors/ui directory')
    p.add_argument('--qml',default='qml6');a=p.parse_args()
    run(a.upstream_ui.resolve(),a.qml)
