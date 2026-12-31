"""Import both entry points from a neutral directory; do not run their main."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as temp:
    for name in ("android-native-stage.py","memcg-delegation-canary.py"):
        # Match normal script execution's sys.path[0], not the current directory.
        code="""import pathlib,runpy,sys
base=pathlib.Path(sys.argv[1]); sys.path.insert(0,str(base))
entry=runpy.run_path(str(base/sys.argv[2]))
helper=entry.get('isolate_cgroup')
assert helper and pathlib.Path(helper.__code__.co_filename).resolve()==base/'cgroup_private.py'
assert helper.__name__=='isolate_cgroup'
"""
        subprocess.run([sys.executable,"-I","-B","-c",code,str(here),name],cwd=temp,
                       env={"PATH":os.defpath},check=True,timeout=5)
        print("PASS standalone imports only:",name)
