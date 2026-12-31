#!/usr/bin/env python3
"""Build two Brazilian OSK resources from the pinned GNOME mobile layouts."""
import json
from pathlib import Path
import sys


def prepare(layout, extended):
    levels = layout['levels']
    if [level['level'] for level in levels] != ['default', 'shift', 'opt', 'opt+shift']:
        raise ValueError('unexpected OSK levels')
    for level in levels:
        rows = level['rows']
        if len(rows) != (5 if extended else 4):
            raise ValueError('unexpected OSK rows')
        name = level['level']
        if name in ('default', 'shift'):
            # In the extended layout, the extra Tab/Ctrl/Alt/arrows row comes FIRST.
            home = rows[2 if extended else 1]
            letters = 'asdfghjkl' if name == 'default' else 'ASDFGHJKL'
            if ([key['strings'][0] for key in home] != list(letters) or
                    home[0].get('leftOffset') != 0.5 or home[-1].get('rightOffset') != 0.5):
                raise ValueError('unexpected mobile home-row geometry')
            # The original nine keys have two half-key margins. Reuse that full
            # unit for ç rather than creating an 11-unit row of smaller keys.
            del home[0]['leftOffset'], home[-1]['rightOffset']
            home.append({'strings': ['ç' if name == 'default' else 'Ç']})
        if not extended:
            # The daily layout spends the emoji shortcut's width on Space.
            # Keep the extended layout's terminal controls and bottom row unchanged.
            if sum(k.get('action') == 'emoji' for k in rows[-1]) != 1:
                raise ValueError('unexpected emoji key')
            rows[-1] = [key for key in rows[-1] if key.get('action') != 'emoji']
            space, = (key for key in rows[-1] if key.get('strings') == [' '])
            space['width'] = 4
        for row in rows:
            width = sum(k.get('width', 1) + k.get('leftOffset', 0) +
                        k.get('rightOffset', 0) for k in row)
            if width != 10:
                raise ValueError(f'{name}: expected 10 units, got {width}')
    layout.update(locale='pt_BR', name='Português (Brasil)')
    return json.dumps(layout, ensure_ascii=False, indent=2) + '\n'


def generate(src: Path) -> None:
    data = src / 'data'
    res = data / 'gnome-shell-osk-layouts.gresource.xml'
    text = res.read_text(encoding='utf-8')
    point = '    <file>pt-mobile.json</file>'
    if text.count(point) != 1 or 'br-mobile.json' in text or 'br-extended-mobile.json' in text:
        raise ValueError('upstream gresource mismatch')
    layouts = data / 'osk-layouts'
    pending = {}
    for suffix, extended in [('mobile', False), ('extended-mobile', True)]:
        target = layouts / f'br-{suffix}.json'
        if target.exists():
            raise ValueError(f'upstream already ships {target.name}')
        model = json.loads((layouts / f'pt-{suffix}.json').read_text(encoding='utf-8'))
        pending[target] = prepare(model, extended)
    for target, payload in pending.items():
        target.write_text(payload, encoding='utf-8')
    resources = '\n'.join(f'    <file>{target.name}</file>' for target in pending)
    res.write_text(text.replace(point, point + '\n' + resources), encoding='utf-8')


if __name__ == '__main__':
    generate(Path(sys.argv[1]))
