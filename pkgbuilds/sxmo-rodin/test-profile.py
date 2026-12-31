#!/usr/bin/env python3
"""Exercise the staged downstream hook and the actual Sxmo hook APIs, no compositor or input access."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

STAGE, UP = map(lambda p: Path(p).resolve(), sys.argv[1:])
sys.argv[1:] = []
PRIVATE = STAGE / 'usr/lib/sxmo-rodin'
PANEL = {'name': 'DSI-1', 'active': True, 'transform':'normal', 'current_mode': {'width': 1220, 'height': 2712}}
VKMS = dict(PANEL, name='Virtual-1', focused=True)
TOUCH = {'type': 'touch', 'name': 'Goodix Touchscreen', 'identifier': '0:0:Goodix_Touchscreen'}
TABLET = dict(TOUCH, type='tablet_tool', identifier='9:9:Tablet')


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.env = dict(os.environ, TMP=str(self.dir), PATH=f"{self.dir}:{PRIVATE}:{UP / 'scripts/core'}:/usr/bin:/bin",
                        XDG_STATE_HOME=str(self.dir), HOME=str(self.dir), SXMO_LISGD_INPUT_DEVICE='/dev/input/example')
        self.env.pop('SXMO_MODEM_GPIO_KEY_RI', None)
        self.tool('swaymsg', '''case "$*" in
 *"get_outputs") cat "$TMP/outputs";;
 *"get_inputs") cat "$TMP/inputs";;
 *"get_bar_config") cat "$TMP/bars";;
 *) printf '%s\\n' "$*" >>"$TMP/commands";;
esac''')

    def tool(self, name, code):
        path = self.dir / name
        path.write_text('#!/bin/sh\n'+code+'\n')
        path.chmod(0o755)

    def run_hook(self, outputs=None, inputs=None, bars=None):
        entries = (('outputs', outputs if outputs is not None else [VKMS, PANEL]),
                   ('inputs', inputs if inputs is not None else [TABLET, TOUCH]),
                   ('bars', bars if bars is not None else ['bar-0']))
        for key, value in entries:
            (self.dir/key).write_text(json.dumps(value))
        p=subprocess.run(['sh','-c','. sxmo_deviceprofile_xiaomi,rodin.sh; exec sxmo_swayinitconf.sh'],
                         env=self.env, capture_output=True)
        log=self.dir/'commands'
        return p.returncode, log.read_text().splitlines() if log.exists() else []

    def test_focus_on_vkms_does_not_redirect_panel_or_tablet(self):
        rc, commands = self.run_hook()
        self.assertEqual(rc,0)
        self.assertIn('-- output DSI-1 scale 3',commands)
        self.assertIn('-- input 0:0:Goodix_Touchscreen map_to_output DSI-1',commands)
        self.assertIn('-- bar bar-0 output DSI-1',commands)
        self.assertIn('-- bar bar-0 position bottom',commands)
        self.assertIn('-- bar bar-0 height 44',commands)
        self.assertFalse(any('Virtual' in x or 'tablet' in x or 'type:touch' in x for x in commands))

    def test_inverted_cutout_preserves_full_free_edge(self):
        rc,commands=self.run_hook(outputs=[dict(PANEL,transform="180"),VKMS])
        self.assertEqual(rc,0)
        self.assertIn('-- bar bar-0 position top',commands)
        self.assertIn('-- bar bar-0 output DSI-1',commands)
        self.assertNotIn('-- bar bar-0 position bottom',commands)
    def test_no_or_ambiguous_panel(self):
        for outputs in ([VKMS], [dict(PANEL,active=False)], [PANEL,dict(PANEL,name='DSI-2')],
                        [dict(PANEL,current_mode={'width':720,'height':1280})]):
            rc, cmds = self.run_hook(outputs=outputs)
            self.assertNotEqual(rc,0); self.assertEqual(cmds,[])

    def test_no_or_ambiguous_goodix(self):
        for ins in ([],[TABLET], [TOUCH,TOUCH], [dict(TOUCH,identifier='0:0:foo;bar')],
                    [dict(TOUCH,name='unrelated touch')]):
            rc, cmds = self.run_hook(inputs=ins)
            self.assertNotEqual(rc,0); self.assertEqual(cmds,[])

    def test_only_one_bar(self):
        rc,cmd = self.run_hook(bars=['a','b'])
        self.assertNotEqual(rc,0);self.assertFalse(cmd)

    def test_upstream_lisgd_receives_node_and_edge_mappings(self):
        self.tool('lisgd','printf "%s\\n" "$@" >"$TMP/gestures"')
        subprocess.run(['sh',str(UP/'configs/default_hooks/sxmo_hook_lisgdstart.sh')],env=self.env,check=True)
        args=(self.dir/'gestures').read_text().splitlines()
        self.assertEqual(args[args.index('-d')+1],'/dev/input/example')
        for binding,action in [('1,LR,L,','rightleftedge'),('1,RL,R,','leftrightedge'),
                               ('1,DU,B,','upbottomedge'),('1,UD,T,','downtopedge')]:
            self.assertTrue(any(x.startswith(binding) and x.endswith(' '+action) for x in args))
        self.assertFalse(any('EVIOCGRAB' in v for v in args))

    def test_real_gesture_dispatch(self):
        # Real upstream gesture handler -> actual typed commands. Only terminal targets stubbed.
        self.tool('sxmo_wm.sh','if [ "$1" = focusedwindow ]; then printf "firefox\\nFirefox\\n"; else echo "wm $*" >>"$TMP/actions"; fi')
        self.tool('sxmo_state.sh','case "$1" in is_locked) exit 1;; *) echo unlock;; esac')
        self.tool('sxmo_keyboard.sh','echo "keyboard $*" >>"$TMP/actions"')
        self.tool('sxmo_dmenu.sh','exit 1')
        self.tool('sxmo_appmenu.sh','echo "menu" >>"$TMP/actions"')
        for gesture in ('rightleftedge','leftrightedge','upbottomedge','downtopedge'):
            subprocess.run(['sh',str(UP/'configs/default_hooks/sxmo_hook_inputhandler.sh'),gesture],env=self.env,check=True)
        self.assertEqual((self.dir/'actions').read_text().splitlines(),
                         ['wm previousworkspace','wm nextworkspace','keyboard open','menu'])

if __name__=='__main__':
    unittest.main()
