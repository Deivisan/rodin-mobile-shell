#!/usr/bin/env python3
"""Check the actual GNOME resources after apply.sh (no running session/device)."""
import argparse
from pathlib import Path
import json
import subprocess
import tempfile


def verify(data, compiler, reader):
    def width(row):
        return sum(key.get('width', 1) + key.get('leftOffset', 0) +
                   key.get('rightOffset', 0) for key in row)
    seen = 0
    with tempfile.TemporaryDirectory(prefix='gnome-rodin-osk-') as tmp:
        out = Path(tmp) / 'osk.gresource'
        subprocess.run([compiler, '--sourcedir', data / 'osk-layouts', '--sourcedir', data, '--target', out,
                        data / 'gnome-shell-osk-layouts.gresource.xml'], check=True)

        def resource(name):
            return json.loads(subprocess.check_output([reader, 'extract', out,
                f'/org/gnome/shell/osk-layouts/{name}.json']))

        for suf, extended in [('mobile', False), ('extended-mobile', True)]:
            layout = resource('br-' + suf)
            original = resource('pt-' + suf)
            if layout['locale'] != 'pt_BR':
                raise ValueError(f'{suf}: language tag or resource alias is wrong')
            for level, source in zip(layout['levels'], original['levels'], strict=True):
                name = level['level']
                rows = level['rows']
                assert name == source['level']
                assert len(rows) == (5 if extended else 4)
                assert all(width(row) == 10 for row in rows), (suf, name, 'width')
                if name in ('default', 'shift'):
                    home = rows[2 if extended else 1]
                    assert home[-1]['strings'] == ['ç' if name == 'default' else 'Ç']
                    assert any('Ã' in key.get('strings', []) if name == 'shift'
                               else 'ã' in key.get('strings', []) for key in home)
                if extended:
                    assert rows[0] == source['rows'][0]  # Tab, Ctrl/Alt, arrows etc
                    assert rows[-1] == source['rows'][-1]
                else:
                    assert all(k.get('action') != 'emoji' for k in rows[-1])
                    assert [k['width'] for k in rows[-1] if k.get('strings') == [' ']] == [4]
                if name.startswith('opt'):
                    assert rows[:-1] == source['rows'][:-1]
                seen += len(rows)
        print(f'{seen} rows across 8 levels from the compiled GResource: '
              '10 units per row; ç/Ç, long press and terminal actions preserved.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('shell', type=Path)
    p.add_argument('--compiler', default='glib-compile-resources')
    p.add_argument('--reader', default='gresource')
    a = p.parse_args()
    verify(a.shell.resolve() / 'data', a.compiler, a.reader)
