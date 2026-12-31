#!/usr/bin/env python3
"""Stage (do not run) the canonical native host probe, pinned by commit AND byte hash."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen

PIN = '4d7533226026ce39920d0e8d9b225347a771b4ba'
FILES = {
    'export.py': '1ad3f68d180b365c28796bb40c7ef5748bf0e71dbe0b9dd3ac5cac083d61c815',
    'presentation.py': '612d6bdc1d4bbd9d80d9e6f4fad7282948a2aa1b243b5c6b06d166308558dd3c',
    'catalog.json': '87389a6f86eb02bcab1784ffd63c5168b6f0538f39d78811cdd31a17707aa756',
}


def stage(dest, source=None):
    repo = Path(__file__).resolve().parents[2]
    if dest.resolve() == Path('/'):
        raise ValueError('pass a disposable staging directory, not /')
    out = dest / 'usr/share/gnome-rodin/host-capabilities'
    content = {}
    for name, checksum in FILES.items():
        key = 'hardware/rodin/' + name
        if source is not None:
            data = (source / name).read_bytes()
        else:
            result = subprocess.run(['git', '-C', repo, 'show', f'{PIN}:{key}'],
                                    capture_output=True, check=False)
            if result.returncode == 0:
                data = result.stdout
            elif (repo / key).is_file():
                # Integrated shallow checkout may already carry the exact pinned bytes.
                data = (repo / key).read_bytes()
            else:
                url = f'https://raw.githubusercontent.com/Deivisan/rodin-mobile-shell/{PIN}/{key}'
                with urlopen(url, timeout=12) as response:
                    data = response.read(65537)
        if sha256(data).hexdigest() != checksum:
            raise ValueError(f'canonical Rodin source mismatch: {name}')
        content[name] = data
    out.mkdir(parents=True, exist_ok=True)
    for name, data in content.items():
        target = out / name
        target.write_bytes(data)
        target.chmod(0o644)


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        raise SystemExit('usage: stage-readout.py STAGE [PINNED_SOURCE_DIR]')
    stage(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) == 3 else None)
