#!/usr/bin/env python3
"""Add actual br resources to GNOME Shell's bundle rather than showing a US fallback."""
import json
from pathlib import Path
import sys

def generate(src: Path) -> None:
    data = src / 'data'
    res = data / 'gnome-shell-osk-layouts.gresource.xml'
    text = res.read_text()
    point = '    <file>pt-mobile.json</file>'
    if text.count(point) != 1 or 'br-mobile.json' in text:
        raise ValueError('upstream gresource mismatch')
    od = data / 'osk-layouts'
    daily = json.loads((od/'pt-mobile.json').read_text())
    for level in daily['levels']:
        rows = level['rows']
        if level['level'] in ('default', 'shift'):
            assert len(rows[1]) == 9
            rows[1].append({'strings':['ç' if level['level'] == 'default' else 'Ç']})
        row = rows[-1]
        rows[-1] = [k for k in row if k.get('action') != 'emoji']
        space, = [k for k in rows[-1] if k.get('strings') == [' ']]
        space['width'] = 4
    (od/'br-mobile.json').write_text(json.dumps(daily, ensure_ascii=False, indent=2)+'\n')
    # Terminal stays separate; reuse pt extended until a pt-BR terminal layout is validated.
    res.write_text(text.replace(point, point+'\n    <file>br-mobile.json</file>\n    <file alias="br-extended-mobile.json">pt-extended-mobile.json</file>'))
if __name__ == '__main__':
    generate(Path(sys.argv[1]))
