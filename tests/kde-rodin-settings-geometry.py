#!/usr/bin/env python3
"""Measure the actual upstream Settings header controls, before/after, using Qt 6 QML."""
import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def header(text):
    off=text.index('header: QQC2.ToolBar')
    start=text.index('QQC2.ToolBar',off)
    count=0
    for i in range(text.index('{',start),len(text)):
        if text[i]=='{': count+=1
        if text[i]=='}':
            count-=1
            if not count: return text[start:i+1]
    raise ValueError('unterminated upstream header')

def frame(qml, src, temp, width, height, mobile):
    q=src/'src/qml'
    main=(q/'Main.qml').read_text()
    metrics='\n'.join(row for row in main.splitlines() if re.search(r'readonly property (bool isWidescreen|real (widescreenThreshold|rodinTouchTarget|rodinSearchTarget)):',row))
    panel=header((q/'SidebarCategoriesPage.qml').read_text()).replace("icon.name: 'application-menu'", "id: measuredMenu; icon.name: 'application-menu'")
    back=header((q/'SidebarSubCategoryPage.qml').read_text()).replace('QQC2.ToolBar {','QQC2.ToolBar { id: backToolbar; width: root.width; height: implicitHeight',1)
    # Application state and i18n are stand-ins; header/layout/control code stays native.
    (temp/'SidebarDelegate.qml').write_bytes((q/'SidebarDelegate.qml').read_bytes())
    harness="""import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import "mock"
QQC2.ApplicationWindow {
 id: root
 visible:true
 width:WIDTH; height:HEIGHT
 title:"Settings"
 readonly property real pageHeaderTextHeight: 32
 function applicationWindow(){return root}
 function i18n(s){return s}
 function popPage(){}
 METRICS
 header: TOOLBAR
 BACKTOOLBAR
 ListView {
   id: list
   anchors.fill: parent
   topMargin: backToolbar.height
   model: ["Teste"]
   delegate: SidebarDelegate { id: delegate; text: modelData }
 }
 Timer {
  interval:150; running:true
  onTriggered:{
    const m=measuredMenu.mapToItem(root.contentItem,0,0)
    const s=searchField.mapToItem(root.contentItem,0,0)
    console.log("RODIN_GEOMETRY",JSON.stringify({width:root.width,height:root.height,mobile:Kirigami.Settings.isMobile,search:searchField.height,menu:[measuredMenu.width,measuredMenu.height],back:backButton.height,row:list.itemAtIndex(0).height,overlap:s.x+searchField.width>m.x+0.5}))
    Qt.exit(0)
  }
 }
}"""
    srcfile=temp/'Measure.qml'
    srcfile.write_text(harness.replace('BACKTOOLBAR',back).replace('TOOLBAR',panel).replace('METRICS',metrics).replace('WIDTH',str(width)).replace('HEIGHT',str(height)))
    env={**os.environ,'HOME':str(temp),'XDG_RUNTIME_DIR':str(temp/'run'),'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software',
         'QT_QUICK_CONTROLS_STYLE':'Fusion','QT_QUICK_CONTROLS_MOBILE':'true' if mobile else 'false',
         'PLASMA_PLATFORM':'phone:handset' if mobile else 'desktop'}
    env.pop('QT_SCALE_FACTOR',None)
    p=subprocess.run([qml,str(srcfile)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=10)
    m=re.search(r'RODIN_GEOMETRY (\{.+\})',p.stdout)
    if p.returncode or not m or 'ReferenceError' in p.stdout or 'TypeError' in p.stdout: raise RuntimeError(p.stdout)
    obj=json.loads(m[1])
    assert obj['mobile']==mobile and not obj['overlap'],obj
    return obj

def run(checkout,qml):
    with tempfile.TemporaryDirectory() as name:
        tmp=Path(name);(tmp/'run').mkdir(mode=0o700);(tmp/'mock').mkdir()
        (tmp/'mock/qmldir').write_text('singleton SettingsApp 1.0 SettingsApp.qml\n')
        (tmp/'mock/SettingsApp.qml').write_text('pragma Singleton\nimport QtQml\nQtObject {property bool showAllModules:false;property string filterString:""}\n')
        out=tmp/'prep'
        subprocess.run([ROOT/'tools/kde-rodin-settings-touch-build.sh',checkout,out],check=True,stdout=subprocess.DEVNULL)
        # Use git archive, not the caller's working tree, for the baseline too.
        baseline=tmp/'before';(baseline/'src/qml').mkdir(parents=True)
        pin='cad1ef84a6780464fa2aa589667904821f9d3979'
        for f in ('Main.qml','SidebarCategoriesPage.qml','SidebarSubCategoryPage.qml','SidebarDelegate.qml'):
            (baseline/'src/qml'/f).write_bytes(subprocess.check_output(['git','-C',checkout,'show',pin+':src/qml/'+f]))
        printed=[]
        for width,height,mobile in ((390,867,True),(444,986,True),(867,390,True),(1024,768,False)):
            before=frame(qml,baseline,tmp,width,height,mobile)
            after=frame(qml,out/'source',tmp,width,height,mobile)
            if mobile:
                assert after['search']>=52 and min(after['menu'])>=48 and min(after['back'],after['row'])>=48,after
            else:
                assert before==after, (before,after)
            printed.append({'before':before,'after':after})
        version=subprocess.check_output([qml,'--version'],env={**os.environ,'QT_QPA_PLATFORM':'offscreen','XDG_RUNTIME_DIR':str(tmp/'run')},stderr=subprocess.STDOUT,text=True).strip()
        print(json.dumps({'scope':'Qt6 host offscreen geometry, not DSI or physical taps','qt':version,'style':'Fusion','plasma_settings_source':pin,'cases':printed},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('upstream',type=Path);p.add_argument('--qml',default='qml6');a=p.parse_args()
    run(a.upstream.resolve(),a.qml)
