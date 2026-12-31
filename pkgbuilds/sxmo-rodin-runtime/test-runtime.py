#!/usr/bin/env python3
"""Run on extracted packages. Does not execute foreign ELF or read real input."""
import json
import os
import pathlib
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

P,R=(pathlib.Path(x).resolve() for x in sys.argv[1:3]); CONTRACT=pathlib.Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None;sys.argv[1:]=[]
class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.td=pathlib.Path(self.t.name)
        self.env=dict(os.environ,HOME=self.t.name, XDG_STATE_HOME=self.t.name,
                      SXMO_STATE=str(self.td/'state'), SXMO_DEVICE_NAME='xiaomi,rodin',SXMO_WM='sway',
                      T=self.t.name, SXMO_LISGD_INPUT_DEVICE='/dev/input/example',
                      PATH=f'{self.t.name}:{P}/usr/lib/sxmo-rodin:{R}/usr/bin:/usr/bin:/bin')
    def stub(self,n,v):
        p=self.td/n;p.write_text('#!/bin/sh\n'+v+'\n');p.chmod(0o755)
    def geom(self, transform, extra=None):
        outputs=[dict(name='Virtual-1',active=True,focused=True,current_mode=dict(width=1220,height=2712),transform='normal'),
                 dict(name='DSI-2',active=True,focused=False,current_mode=dict(width=1220,height=2712),transform=transform)]
        if extra:outputs.append(extra)
        (self.td/'outputs').write_text(json.dumps(outputs))
        self.stub('swaymsg','cat "$T/outputs"')
    def test_osk_targets_dsi_and_preserves_logical_size(self):
        self.geom('normal')
        self.stub('wvkbd-mobintl','printf "%s %s %s\\n" "$WVKBD_OUTPUT_NAME" "$WVKBD_HEIGHT" "$WVKBD_LANDSCAPE_HEIGHT"')
        self.assertEqual(sp.check_output(['rodin-sxmo-osk'],env=self.env,text=True).strip(),'DSI-2 270 145')
    def test_mirrored_and_ambiguous_panels_do_not_open_osk(self):
        self.stub('wvkbd-mobintl','touch "$T/entered"')
        for t,extra in (('flipped',None),('normal',dict(name='DSI-3',active=True,current_mode=dict(width=1220,height=2712),transform='normal'))):
            self.geom(t,extra)
            p=sp.run(['rodin-sxmo-osk'],env=self.env,capture_output=True)
            self.assertNotEqual(p.returncode,0);self.assertFalse((self.td/'entered').exists())
    def test_portrait_and_rotations_in_real_lisgd_hook(self):
        hook=(R/'usr/share/sxmo/default_hooks/sxmo_hook_lisgdstart.sh').read_text()
        # Only relocate the compiled-in installation prefix for this extracted pkg.
        ph=self.td/'test-hook'; ph.write_text(hook.replace('/usr/lib/sxmo-utils-rodin',str(R/'usr/lib/sxmo-utils-rodin')))
        self.stub('lisgd','printf "%s\\n" "$@"')
        for transform,orientation in [('normal','0'),('90','3'),('180','2'),('270','1')]:
            self.geom(transform)
            args=sp.check_output(['sh',str(ph)],env=self.env,text=True).splitlines()
            for key,value in [('-w','1220'),('-h','2712'),('-o',orientation),('-d','/dev/input/example')]:
                self.assertEqual(args.count(key),1)
                self.assertEqual(args[args.index(key)+1],value)
            self.assertTrue(any(a.startswith('1,DU,B,') for a in args))
    def test_supervisor_bounds_stale_job_and_gates_gestures(self):
        for cmd in ['lisgd','superd','wvkbd-mobintl','sleep']:self.stub(cmd,'exit 0')
        self.stub('sxmo_jobs.sh','echo "$*" >> "$T/jobs"')
        self.stub('superctl','echo "$*" >> "$T/calls"; test -f "$T/ready"')
        hook=R/'usr/share/sxmo/default_hooks/sxmo_hook_start.sh'
        p=sp.run([str(hook)],env=self.env,capture_output=True,timeout=3)
        self.assertNotEqual(p.returncode,0)
        self.assertEqual((self.td/'calls').read_text().splitlines(),['status']*6)
        self.assertIn('stop daemon_manager',(self.td/'jobs').read_text())
        (self.td/'ready').touch()
        sp.run([str(hook)],env=self.env,check=True,timeout=3)
        self.assertEqual((self.td/'calls').read_text().splitlines()[-2:],['status','start sxmo_hook_lisgd'])
        self.assertEqual((self.td/'state').read_text(),'unlock')
        (self.td/'state').write_text('lock')
        before=(self.td/'calls').read_text().splitlines().count('start sxmo_hook_lisgd')
        p=sp.run([str(hook)],env=self.env,capture_output=True,timeout=3)
        self.assertNotEqual(p.returncode,0);self.assertEqual((self.td/'state').read_text(),'lock')
        self.assertEqual((self.td/'calls').read_text().splitlines().count('start sxmo_hook_lisgd'),before)
    def test_rotation_ignores_focused_virtual_output(self):
        self.geom('normal')
        self.stub('swaymsg','if [ "$1" = -r ]; then cat "$T/outputs"; else echo "$*" >> "$T/ops"; fi')
        self.stub('superctl','exit 0'); self.stub('sxmo_hook_rotate.sh','exit 0'); self.stub('rodin-sxmo-map-panel','touch "$T/geometry-updated"')
        rotate=str(R/'usr/bin/sxmo_rotate.sh')
        sp.run([rotate,'rotright'],env=self.env,check=True)
        self.assertEqual((self.td/'ops').read_text().strip(),'-- output DSI-2 transform 90')
        self.assertTrue((self.td/'geometry-updated').exists())
        (self.td/'outputs').write_text('[]')
        p=sp.run([rotate,'rotleft'],env=self.env,capture_output=True)
        self.assertNotEqual(p.returncode,0)
        self.assertEqual(len((self.td/'ops').read_text().splitlines()),1)
    def test_canonical_status_projection_and_staleness(self):
        import importlib.machinery, importlib.util
        from unittest import mock
        l=importlib.machinery.SourceFileLoader("status",str(R/'usr/bin/rodin-sxmo-periodics'))
        m=importlib.util.module_from_spec(importlib.util.spec_from_loader(l.name,l));l.exec_module(m)
        report={"schema":"org.rodin.host-capabilities/1","scope":"host-readonly","view":"cards",
                "epoch":"x","sampled_boottime_ms":10_000,"expires_boottime_ms":25_000,
                "items":[{"id":"power.battery_level","source":"power_supply:bms/capacity","text":"47%"},
                         {"id":"wifi.link","source":"nl80211:iw/wlan0/link","text":"Conectado"}]}
        self.assertEqual(m.projection(report,"x",11_000),["47%","Wi-Fi"])
        for epoch,t in (("y",11000),("x",9999),("x",25000),("x",19001),(None,11000)):
            self.assertEqual(m.projection(report,epoch,t),[])
        report["items"][1]["source"]="sysfs:operstate"
        self.assertEqual(m.projection(report,"x",11000),["47%"])
        report["items"].append(report["items"][0]);self.assertEqual(m.projection(report,"x",11000),[])
        report["items"]=[];self.assertEqual(m.projection(report,"x",11000),[])
        with mock.patch.object(m,"EXPORTER",self.td/'missing'):
            self.assertEqual(m.read_cards(),[])
            self.assertRegex(m.line(),r"^\d\d:\d\d$")
    def test_session_discards_parent_dbus_before_explicit_private_bus(self):
        import stat
        text=(P/'usr/bin/rodin-sxmo-session').read_text()
        # Relocate immutable paths in the exact script under test, not the logic.
        dt=self.td/'compatible';dt.write_bytes(b'xiaomi,rodin\0mediatek,mt6899\0')
        script=self.td/'session'
        text=text.replace('/proc/device-tree/compatible',str(dt)).replace('/usr/lib/sxmo-rodin/rodin-goodix',str(self.td/'goodix'))
        support=CONTRACT or self.td/'missing-contract'
        fixture_root=self.td/'host'
        text=text.replace('/usr/share/rodin-host-capabilities',str(support)).replace('/usr/bin/python3','python3')
        text=text.replace('root = Path("/")',f'root = Path("{fixture_root}")')
        # Test host may run as its real ordinary user or uid=0 in a sandbox.
        text=text.replace("""[ "$(id -u)" != 0 ] || fail 'use a normal seat user'""", 'true # no real login in this fixture')
        script.write_text(text)
        for k in ('sway','swaymsg','udevadm','lisgd','wvkbd-mobintl','superd','superctl','bemenu','sxmo_swayinit.sh','dbus-run-session'):
            self.stub(k,'exit 0')
        self.stub('goodix','echo /dev/input/fixture')
        self.stub('flock', """printf '%s\\n' "$@" >"$T/argv"
          printenv >"$T/env" """)
        rt=self.td/'run';rt.mkdir(mode=0o700)
        e=dict(self.env,XDG_CACHE_HOME=str(self.td/'cache'),XDG_CONFIG_HOME=str(self.td/'config'),XDG_RUNTIME_DIR=str(rt),DBUS_SESSION_BUS_ADDRESS="fixture-parent-bus",DBUS_STARTER_ADDRESS="fixture-parent-starter")
        e.pop("WAYLAND_DISPLAY",None);e.pop("DISPLAY",None);e.pop("SWAYSOCK",None);e.pop("WAYLAND_SOCKET",None)
        sp.run(['sh',str(script)],env=e,check=True)
        args=(self.td/'argv').read_text().splitlines()
        self.assertEqual(args[-3:],['dbus-run-session','--','sxmo_swayinit.sh'])
        env=(self.td/'env').read_text()
        self.assertNotIn("fixture-parent-bus",env);self.assertNotIn("fixture-parent-starter",env)
        self.assertNotIn("SXMO_STATE=",env);self.assertIn("XDG_RUNTIME_DIR="+str(rt)+"/rodin-sxmo.",env)
        p=sp.run(['sh',str(script)],env=dict(e,WAYLAND_SOCKET="4"),capture_output=True)
        self.assertNotEqual(p.returncode,0)
        dt.write_bytes(b'mediatek,mt6899\0')
        p=sp.run(['sh',str(script)],env=e,capture_output=True)
        self.assertNotEqual(p.returncode,0) # generic SoC by itself never selects the profile
        if CONTRACT:
            # Exercise the canonical evaluator and its full generic-DT fixture,
            # not a hand-invented positive receipt.
            import importlib
            sys.path.insert(0,str(CONTRACT))
            try:
                fixture=importlib.import_module("test_export")
                for name,value in fixture.FILES.items():
                    fp=fixture_root/name;fp.parent.mkdir(parents=True,exist_ok=True);fp.write_text(value)
            finally:
                sys.path.pop(0)
            sp.run(['sh',str(script)],env=e,check=True)
            self.assertIn("SXMO_DEVICE_NAME=xiaomi,rodin",(self.td/'env').read_text())
            (fixture_root/'run/rodin-boot-tag').write_text("another-cohort")
            p=sp.run(['sh',str(script)],env=e,capture_output=True)
            self.assertNotEqual(p.returncode,0)
    def test_status_bar_is_bottom_before_ipc_and_font_not_inside_colors(self):
        s=(R/'usr/share/sxmo/appcfg/sway_template').read_text()
        bar=s.split('\nbar {',1)[1].split('\n}\n',1)[0]
        outer,colors=bar.split('    colors {')
        for v in ('position bottom','height 44','font pango:DejaVu Sans 11','rodin-sxmo-periodics'):
            self.assertIn(v,outer)
        self.assertNotIn('font ',colors);self.assertIn('focused_workspace #379bcd',colors)
        self.assertNotIn('1:1:gpio_keys',s);self.assertNotIn('TWL4030_Keypad',s)
        self.assertNotIn('include /etc/sway/config.d/*',s)
    def test_no_host_auth_or_privileged_policy(self):
        for absent in ('etc/doas.d','etc/polkit-1','usr/lib/udev/rules.d','etc/profile.d','etc/systemd','usr/share/sxmo/doas'):
            self.assertFalse((R/absent).exists())
        for p in R.rglob('*'):
            self.assertFalse(p.is_file() and p.suffix in ('.ogg','.wav'))
    def test_eight_arm64_executables(self):
        names='sxmo_aligned_sleep sxmo_sleep sxmo_status_led sxmo_vibrate lisgd wvkbd-mobintl superd superctl'.split()
        for n in names:
            f=R/'usr/bin'/n
            h=sp.check_output(['readelf','-h',str(f)],env=dict(os.environ,LC_ALL='C'),text=True)
            self.assertRegex(h,r'Machine:\s+AArch64')
            d=sp.check_output(['readelf','-d',str(f)],env=dict(os.environ,LC_ALL='C'),text=True)
            self.assertNotIn('RPATH',d);self.assertNotIn('RUNPATH',d)
            if n=='lisgd':self.assertIn('libinput.so',d);self.assertNotIn('libX11',d)
            if n=='wvkbd-mobintl':self.assertIn('libwayland-client.so',d)
if __name__=='__main__':
    unittest.main()
