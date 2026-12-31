#!/usr/bin/env python3
"""Build the two private Konsole toolbar overrides offline from its pinned sources."""
import argparse
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET

# KDE/konsole v26.12.0, commit 205ade03edd5ae3a404708b8fa355753daaf5301.
SPECS = {
    'konsoleui.rc': ('a6fe914563963963e23e351e05a2821774b16de52b6b6666d21babf143dabad4',
                     'mainToolBar', ('new-tab', 'split-view'), ('new-tab',)),
    'sessionui.rc': ('456f0930cdffa883d412a65b9bb2b8cfb384351b8aeaf446da0286a10e82c98d',
                     'sessionToolbar', ('edit_copy', 'edit_paste', 'edit_find', 'hamburger_menu'),
                     ('edit_paste', 'hamburger_menu')),
}

def build(source, dest):
    output = {}
    for name, (sha, toolbar, before, after) in SPECS.items():
        data = (source / 'desktop' / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError(f'unsupported Konsole XML: {name}')
        root = ET.fromstring(data)
        node, = root.findall(f"./ToolBar[@name='{toolbar}']")
        if tuple(el.get('name') for el in node.findall('Action')) != before:
            raise ValueError(f'unsupported action list: {name}')
        for child in list(node):
            if child.tag == 'Spacer' or (child.tag == 'Action' and child.get('name') not in after):
                node.remove(child)
        # Keep version, complete menubar/context menus, Merge and action groups.
        output[name] = b'<?xml version="1.0"?>\n<!DOCTYPE gui SYSTEM "kpartgui.dtd">\n' + ET.tostring(root, encoding='utf-8') + b'\n'
    dest.mkdir()  # Fresh directory only; never overwrite an existing profile.
    for name, data in output.items():
        (dest / name).write_bytes(data)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    build(args.source, args.output)
