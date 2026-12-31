#!/usr/bin/env python3
"""Exercise the exact Folio drawer metrics and labels in Qt Quick without a compositor."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
UI='containments/homescreens/folio/qml'
PIN='31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0'
PLASMA_PIN='3e0d12038f6e78a8f5f7cefeb1b1a7e5bd969f0c'
NAMES=['Mozilla Firefox','Google Chrome','Ladybird','OpenCode Dev','Telegram Desktop','VLC media player','Configurações Móveis','Hardware Local','Thunar File Manager','Thunar Preferences']

def setup(tmp,mobile,plasma):
    candidate=tmp/'candidate'
    subprocess.run([str(ROOT/'tools/kde-rodin-folio-build.sh'),str(mobile),str(candidate)],check=True,stdout=subprocess.DEVNULL)
    old=tmp/'old';old.mkdir()
    new=tmp/'new';(new/'delegate').mkdir(parents=True);(new/'private').mkdir()
    def original(path):
        return subprocess.check_output(['git','-C',str(mobile),'show',f'{PIN}:{UI}/{path}'],text=True)
    before=original('delegate/DelegateLabel.qml')
    after=(candidate/'source'/UI/'delegate/DelegateLabel.qml').read_text()
    # Unused typed app-model import is not needed to exercise the label.
    for text,dest in [(before,old/'DelegateLabel.qml'),(after,new/'delegate/DelegateLabel.qml')]:
        assert 'Folio.' not in text
        dest.write_text(text.replace('import plasma.applet.org.kde.plasma.mobile.homescreen.folio as Folio\n',''))
    for f in ['DrawerMetrics.qml','PillTabBar.qml']:
        shutil.copy(candidate/'source'/UI/'private'/f,new/'private'/f)
    # Actual upstream Plasma component, not substitute font/layout control.
    module=tmp/'imports/org/kde/plasma/components';module.mkdir(parents=True)
    label=subprocess.check_output(['git','-C',str(plasma),'show',f'{PLASMA_PIN}:src/declarativeimports/plasmacomponents3/Label.qml'],text=True)
    (module/'Label.qml').write_text(label)
    (module/'qmldir').write_text('module org.kde.plasma.components\nLabel 3.0 Label.qml\n')
    header0=original('AppDrawerHeader.qml');header1=(candidate/'source'/UI/'AppDrawerHeader.qml').read_text()
    assert 'Layout.minimumHeight: root.handsetPortrait ? 52 : 0' in header1
    assert 'implicitHeight: root.handsetPortrait ? Math.max(48, Kirigami.Units.gridUnit * 1.5)' in header1
    scrim=(candidate/'source'/UI/'AppDrawer.qml').read_text()
    scrim=scrim[scrim.index('    Rectangle {',scrim.index('// An inexpensive backdrop')):scrim.index('    // App drawer container')]
    scrim=scrim.replace('Screen.height > Screen.width','root.height > root.width')
    return scrim

def frame(tmp,qml,w,h,icons,env,scrim):
    path=tmp/'Probe.qml';png=tmp/'frame.png'
    code='''import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "old" as Old
import "new/delegate" as New
import "new/private"
Window {
 id: root
 width: WIDTH; height: HEIGHT; visible: true
 color: "#ffffff"
 property real iconSize: ICONSIZE
 property bool portrait: height > width
 // These are the exact original AbstractAppDrawerGrid and AppDrawerAppGrid
 // expressions; screen dimensions supplied by this host harness.
 readonly property real iconPad: Kirigami.Units.largeSpacing * 5
 readonly property real minMargin: Kirigami.Units.largeSpacing
 readonly property real maxMargin: Kirigami.Units.gridUnit * 26
 readonly property real baseHorizontalMargin: Math.max(Math.round(width * 0.125) - Kirigami.Units.gridUnit * 2.25, minMargin)
 readonly property real horizontalMargin: Math.min(Math.max((width - maxMargin) * .5, minMargin), baseHorizontalMargin)
 readonly property int baseColumns: Math.min(Math.max(Math.round(width / (iconSize + iconPad + horizontalMargin * 0.5)), 4), 8)
 readonly property real legacyMargin: portrait ? Math.max(Kirigami.Units.largeSpacing, horizontalMargin * .25) : horizontalMargin
 readonly property real legacyCellWidth: Math.floor((width - 2 * legacyMargin) / baseColumns)
 readonly property real legacyLabelHeight: oldSample.implicitHeight
 readonly property real legacyCellHeight: Math.max(iconSize + legacyLabelHeight + Kirigami.Units.gridUnit * 2, legacyCellWidth * .75)
 Old.DelegateLabel { id: oldSample; text:"M"; visible:false }
 DrawerMetrics {
  id: metrics
  viewportWidth: root.width; portrait: root.portrait; iconSize: root.iconSize
  legacyColumns: root.baseColumns; legacyMargin: root.legacyMargin; legacyLabelHeight: root.legacyLabelHeight
  labelSpacing: Kirigami.Units.smallSpacing
 }
 // Exact new scrim primitive, on a white fixture instead of private wallpaper.
 Rectangle {
  id: captureSurface; anchors.fill: parent; color: "white"
  SCRIM
 }
 Item {
   id: below; visible:false
   Repeater {
    id: oldLabels; model: APPS
    delegate: Old.DelegateLabel {
     text:modelData
     width: root.legacyCellWidth - Kirigami.Units.smallSpacing * 2
     height: root.legacyLabelHeight
    }
   }
   Repeater {
    id: newLabels; model: APPS
    delegate: New.DelegateLabel {
     text:modelData; handsetDrawerLabel: metrics.handsetPortrait
     width: metrics.cellWidth - Kirigami.Units.smallSpacing * 2
     height: metrics.labelHeight
    }
   }
 }
 // Real Kirigami SearchField and exact PillTabBar: geometry of the
 // production minimum/implicit height expressions, without fake app model.
 ColumnLayout {
  width: root.width - 2 * (Kirigami.Units.gridUnit + Kirigami.Units.largeSpacing)
  visible:false
  Kirigami.SearchField {
   id: oldSearch
   Layout.fillWidth: true
   topPadding: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing
   bottomPadding: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing
  }
  PillTabBar {
   id: oldPill
   Layout.alignment: Qt.AlignHCenter
   implicitHeight: Kirigami.Units.gridUnit * 1.5
   font: Kirigami.Theme.smallFont
   model:["All Apps","Categories"]
  }
  Kirigami.SearchField {
   id:newSearch
   Layout.fillWidth: true
   Layout.minimumHeight: metrics.handsetPortrait ? 52 : 0
   topPadding: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing
   bottomPadding: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing
  }
  PillTabBar {
   id:newPill
   Layout.alignment: Qt.AlignHCenter
   implicitHeight: metrics.handsetPortrait ? Math.max(48, Kirigami.Units.gridUnit * 1.5) : Kirigami.Units.gridUnit * 1.5
   font: Kirigami.Theme.smallFont
   model:["All Apps","Categories"]
  }
 }
 Timer {
  interval:200; running:true
  onTriggered: {
   let letters=[]
   for(let i=0;i<oldLabels.count;i++){
    const a=oldLabels.itemAt(i), b=newLabels.itemAt(i)
    letters.push({text:a.text,before:[a.lineCount,a.truncated,a.contentHeight,a.height,a.font.pointSize],after:[b.lineCount,b.truncated,b.contentHeight,b.height,b.font.pointSize]})
   }
   console.log("RESULT",JSON.stringify({before:{columns:root.baseColumns,cell:[root.legacyCellWidth,root.legacyCellHeight],label:root.legacyLabelHeight,header:[oldSearch.height,oldPill.height]},after:{columns:metrics.columns,cell:[metrics.cellWidth,metrics.cellHeight],label:metrics.labelHeight,header:[newSearch.height,newPill.height]},handset:metrics.handsetPortrait,labels:letters}))
   captureSurface.grabToImage(function(result){result.saveToFile(FRAME);Qt.quit()})
  }
 }
}
'''
    for token,val in {'WIDTH':w,'HEIGHT':h,'ICONSIZE':icons,'APPS':json.dumps(NAMES,ensure_ascii=False),'SCRIM':scrim,'FRAME':json.dumps(str(png))}.items():
        code=code.replace(token,str(val))
    path.write_text(code)
    if png.exists():png.unlink()
    p=subprocess.run([qml,str(path)],env=env,capture_output=True,text=True,timeout=15)
    if p.returncode or not png.exists():raise RuntimeError(p.stderr)
    match=re.search(r'RESULT (\{.*\})',p.stderr);assert match,p.stderr
    r=json.loads(match.group(1))
    with Image.open(png) as im:r['backdrop_rgb']=list(im.convert('RGB').getpixel((w//2,h//2)))
    r['screen']=[w,h];r['icon']=icons
    return r

def run(mobile,plasma,qml):
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d);scrim=setup(tmp,mobile,plasma)
        runtime=tmp/'runtime';runtime.mkdir(mode=0o700)
        env={**os.environ,'QT_QUICK_BACKEND':'software','QT_QUICK_CONTROLS_STYLE':'Fusion','QT_QPA_PLATFORM':'offscreen','QT_SCALE_FACTOR':'1','XDG_RUNTIME_DIR':str(runtime),'QML_IMPORT_PATH':str(tmp/'imports')+os.pathsep+os.environ.get('QML_IMPORT_PATH','')}
        cases=[]
        for w,h,icon in [(390,867,48),(444,986,48),(390,867,100),(867,390,48),(1024,768,48)]:
            r=frame(tmp,qml,w,h,icon,env,scrim);a,b=r['before'],r['after']
            if r['handset']:
                assert b['columns']<=4 and b['cell'][0]>=icon and b['cell'][1]>=104
                assert b['header'][0]>=52 and b['header'][1]>=48
                assert max(r['backdrop_rgb'])<40,r
                assert all(row['after'][0]<=2 and row['after'][2]<=row['after'][3] for row in r['labels']),r
                assert sum(row['after'][1] for row in r['labels'])<sum(row['before'][1] for row in r['labels']),r
                if icon==48:assert not any(row['after'][1] for row in r['labels'][:7]),r
            else:
                assert a==b and r['backdrop_rgb']==[255,255,255],r
                assert all(row['before']==row['after'] for row in r['labels']),r
            cases.append(r)
        qt=subprocess.check_output([qml,'--version'],env=env,stderr=subprocess.STDOUT,text=True).strip()
        print(json.dumps({'scope':'host Qt Quick exact DrawerMetrics/DelegateLabel/PC3 Label/PillTabBar; isolated layout and scrim, not Folio runtime or DSI','qt':qt,'source':PIN,'plasma_label_source':PLASMA_PIN,'cases':cases},indent=2,ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mobile',type=Path);p.add_argument('plasma',type=Path);p.add_argument('--qml',default='qml6')
    a=p.parse_args();run(a.mobile,a.plasma,a.qml)
