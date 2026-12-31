#!/usr/bin/python3
"""Verify the actual terminal keymap via libxkbcommon plus Rodin's touch resource."""
import argparse
import ctypes as C
import ctypes.util
import json
from pathlib import Path
import subprocess


def verify(keymap, layout, plain):
    import unittest
    check = unittest.TestCase()
    actual, other = json.loads(layout), json.loads(plain)
    check.assertEqual(other["locale"], "en")
    check.assertEqual(actual["locale"], "pt-BR")
    for layer, cedilla, direct in ((0, "ç", "/"), (1, "Ç", "|")):
        rows = actual["levels"][layer]["rows"]
        check.assertIn([cedilla], rows[1])
        check.assertIn([direct], rows[3])
        check.assertEqual(rows[1][:-1], other["levels"][layer]["rows"][1])
    for layer in (2, 3):
        check.assertEqual(actual["levels"][layer], other["levels"][layer])

    # Compile the serialized compositor keymap, no key injection or device
    # access. Wayland virtual keyboard uses evdev+8 in the XKB file.
    lib = C.CDLL(ctypes.util.find_library("xkbcommon") or "libxkbcommon.so.0")
    ptr, num, txt = C.c_void_p, C.c_uint32, C.c_char_p
    def function(name, restype, *argtypes):
        fn = getattr(lib, "xkb_" + name)
        fn.argtypes, fn.restype = argtypes, restype
        return fn
    ctx = function("context_new", ptr, num)(0)
    check.assertTrue(ctx)
    k = function("keymap_new_from_string", ptr, ptr, txt, num, num)(ctx, keymap, 1, 0)
    check.assertTrue(k)
    state = function("state_new", ptr, ptr)(k)
    check.assertTrue(state)
    try:
        code = function("keymap_key_by_name", num, ptr, txt)
        mod = function("keymap_mod_get_index", num, ptr, txt)
        mask = function("state_update_mask", num, ptr, num, num, num, num, num, num)
        utf = function("state_key_get_utf32", num, ptr, num)
        sym = function("state_key_get_one_sym", num, ptr, num)
        check.assertEqual(code(k, b"AB11"), 89 + 8)
        shift, ctrl = mod(k, b"Shift"), mod(k, b"Control")
        check.assertLess(max(shift, ctrl), 32)
        for mods, key, expected in [(0, b"AB11", "ç"), (1 << shift, b"AB11", "Ç"),
                                     (0, b"AB10", "/"), (1 << shift, b"BKSL", "|"),
                                     (1 << ctrl, b"AB03", "\x03")]:
            mask(state, mods, 0, 0, 0, 0, 0)
            check.assertEqual(utf(state, code(k, key)), ord(expected))
        mask(state, 0, 0, 0, 0, 0, 0)
        check.assertEqual(sym(state, code(k, b"TAB")), 0xff09)
        check.assertEqual(sym(state, code(k, b"ESC")), 0xff1b)
    finally:
        function("state_unref", None, ptr)(state)
        function("keymap_unref", None, ptr)(k)
        function("context_unref", None, ptr)(ctx)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--source", type=Path, help="patched Stevia checkout")
    g.add_argument("--elf", type=Path, help="staged Stevia executable (does not execute it)")
    a = ap.parse_args()
    if a.source:
        blobs = [(a.source / f).read_bytes() for f in
                 ["data/keymap.txt", "src/rodin-terminal-br.json", "src/layouts/terminal.json"]]
    else:
        blobs = [subprocess.check_output(["gresource", "extract", a.elf,
                 "/mobi/phosh/stevia/" + f]) for f in
                 ["keymap.txt", "layouts/terminal+br.json", "layouts/terminal.json"]]
    verify(*blobs)
    print("Terminal pt-BR e mapa XKB: ç/Ç, /, |, Tab, Escape e Ctrl+C verificados; sem I/O.")
