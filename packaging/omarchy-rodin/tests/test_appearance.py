"""Run the donor wallpaper resolver, matching gallery adapter and Qt controls in isolation."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

P = Path(__file__).resolve().parents[1]
UP = os.environ.get("RODIN_OMARCHY_UPSTREAM")
QT = os.environ.get("RODIN_QMLTESTRUNNER")

@unittest.skipUnless(UP, "provide pinned Omarchy checkout")
class Appearance(unittest.TestCase):
    def test_external_wallpaper_in_real_donor(self):
        # No call to donor sync() (which might signal daemons). Only inspect the
        # same read-only resolver called by sync() for an existing current theme.
        spec = importlib.util.spec_from_file_location("donor",Path(UP)/"overlay/mobile/theme.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); mod.ROOTS=[];mod.CONFIG=root;mod.MOBILE=root/"mobile"
            current=root/"current/theme"; (current/"backgrounds").mkdir(parents=True)
            mine=root/"my/papel.png";mine.parent.mkdir();mine.write_bytes(b"personal")
            stock=current/"backgrounds/papel.png";stock.write_bytes(b"catalog")
            link=current.parent/"background";link.symlink_to(mine)
            data=mod.wallpaper_state("tema",current)
            self.assertEqual(data["index"],0)
            self.assertEqual(data["path"],str(mine))
            self.assertEqual(data["choices"][0]["path"],str(stock))
            self.assertEqual(link.resolve(),mine)
            self.assertEqual(mine.read_bytes(),b"personal")

    def test_gallery_backend_accepts_only_catalog_paths(self):
        exe=P.parents[1]/"visual-qa/omarchy-native-gallery-adapter/bin/omarchy-mobile-theme"
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); env={**os.environ,'HOME':str(root)}
            theme=root/'.local/share/omarchy-mobile/themes/tokyo-night'
            (theme/'backgrounds').mkdir(parents=True);(theme/'colors.toml').write_text('')
            for name in ['a.png','b.png']: (theme/'backgrounds'/name).touch()
            path=theme/'backgrounds/b.png'; args=[sys.executable,exe,'background','set']
            result=json.loads(subprocess.check_output([*args,path],env=env))
            self.assertEqual(result['wallpaper']['path'],str(path))
            refuse=subprocess.run([*args,root/'outside/b.png'],env=env,capture_output=True)
            self.assertNotEqual(refuse.returncode,0)
            self.assertEqual(json.loads(subprocess.check_output([sys.executable,exe,'sync'],env=env))['wallpaper']['path'],str(path))

    @unittest.skipUnless(QT,"provide real Qt Quick Test runner")
    def test_real_qt_appearance_fragments(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); prepared=root/'stage'; fixture=root/'fixture'
            subprocess.run([sys.executable,P/'prepare.py',UP,prepared],check=True)
            shutil.copytree(P/'tests/appearance',fixture)
            qml=(prepared/'overlay/mobile/kit/AppearancePage.qml').read_text()
            functions=qml[qml.index('    function themeItems()'):qml.index('    function closePicker(')]
            props=qml[qml.index('    property var installedFonts'):qml.index('    readonly property var preloadUrls')]
            view=qml[qml.index('            ListView {\n                id: fontListView'):qml.index('            Text {\n                width: parent.width\n                horizontalAlignment: Text.AlignHCenter\n                text: page.activePicker')]
            (fixture/'Prepared.qml').write_text('import QtQuick\nimport QtQuick.Layouts\nimport "."\nItem {\n id: page\n readonly property alias fontView: fontListView\n readonly property alias selectedWall: wallpaperFlow.index\n QtObject { id: wallpaperFlow; property int index: -1; function selectIndex(i, immediate) { index=i; } }\n QtObject { id: themeFlow; function selectIndex(i, immediate) {} }\n QtObject { id: fontSet; property string payload; property bool running }\n function closePicker() {}\n'+props+functions+view+'\n}')
            palette=(P/'tests/modal/MobileTheme.qml').read_text().replace('readonly property string fontFamily','property string fontFamily').replace('    function radius(n)','    property var state: ({})\n    property var wallpaperSet: []\n    function selectWallpaper(arg) { wallpaperSet=wallpaperSet.concat([arg]); }\n    function radius(n)')
            (fixture/'MobileTheme.qml').write_text(palette)
            shutil.copyfile(P/'tests/modal/qmldir',fixture/'qmldir')
            runtime=root/'runtime';runtime.mkdir(mode=0o700)
            env={**os.environ,'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software','XDG_RUNTIME_DIR':str(runtime),'XDG_CACHE_HOME':str(root/'cache')}
            subprocess.run([QT,'-input',fixture,'-o','-,txt'],cwd=root,env=env,check=True,timeout=45)
