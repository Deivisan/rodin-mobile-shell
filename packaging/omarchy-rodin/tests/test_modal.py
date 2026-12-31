"""Render real pinned picker/scrim QML in Qt Quick's offscreen software backend."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

P = Path(__file__).resolve().parents[1]
UPSTREAM = os.environ.get("RODIN_OMARCHY_UPSTREAM")
RUNNER = os.environ.get("RODIN_QMLTESTRUNNER")


@unittest.skipUnless(UPSTREAM and RUNNER, "set RODIN_OMARCHY_UPSTREAM and RODIN_QMLTESTRUNNER")
class ModalRenderer(unittest.TestCase):
    def test_real_qtquick_component(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            prepared, fixture = root/"overlay", root/"fixture"
            subprocess.run([sys.executable,P/"prepare.py",UPSTREAM,prepared],check=True)
            shutil.copytree(P/"tests/modal",fixture)
            for name in ("MenuOverlay.qml", "ChoicePicker.qml"):
                shutil.copyfile(prepared/"overlay/mobile/kit"/name,fixture/name)
            cache = root/"cache"; cache.mkdir()
            runtime = root/"runtime"; runtime.mkdir(mode=0o700)
            env = {**os.environ,"LC_ALL":"pt_BR.UTF-8","LANG":"pt_BR.UTF-8",
                   "QT_QPA_PLATFORM":"offscreen","QT_QUICK_BACKEND":"software",
                   "XDG_RUNTIME_DIR":str(runtime),"XDG_CACHE_HOME":str(cache)}
            subprocess.run([RUNNER,"-input",fixture,"-o","-,txt"],env=env,cwd=root,check=True,timeout=45)
            dest = os.environ.get("RODIN_MODAL_CAPTURE")
            if dest:
                # Opt in explicitly; never replace an existing screenshot.
                with Path(dest).open("xb") as out, (root/"picker-390x868.png").open("rb") as image:
                    shutil.copyfileobj(image, out)
