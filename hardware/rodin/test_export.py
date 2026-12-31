"""Offline fixtures, not captures or real sensor readings."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import export as h
from presentation import HOST_READOUTS

CAT = h.read_json(h.ROOT/'catalog.json')
FILES = {'etc/os-release':'ID=archarm', 'proc/1/comm':'systemd',
         'proc/self/mountinfo':'42 1 8:94 / / rw - ext4 /dev/sdc94 rw\n',
         'proc/sys/kernel/osrelease':h.KERNEL, 'etc/rodin-persist-marker':h.MARKER,
         'run/rodin-boot-tag':CAT['target']['cohort_tag'],
         'sys/firmware/devicetree/base/compatible':'mediatek,MT6899\0',
         'proc/sys/kernel/random/boot_id':'11111111-1111-4111-8111-111111111111',
         'sys/class/leds/lcd-backlight/max_brightness':'4095',
         'sys/class/leds/lcd-backlight/brightness':'4095',
         'sys/class/power_supply/bms/capacity':'0',
         'sys/class/thermal/thermal_zone5/type':'soc_max',
         'sys/class/thermal/thermal_zone5/temp':'43675',
         'sys/class/net/wlan0/wireless/test_marker':''}
LINK='Connected to 12:34:56:78:9a:bc (on wlan0)'

class TestExport(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        for f,t in FILES.items(): self.put(f,t)

    def put(self, f, t):
        p=self.root/f
        p.parent.mkdir(parents=True, exist_ok=True);p.write_text(t)

    def run_export(self,wifi=lambda: LINK, clock=lambda: 1000):
        return h.sample(CAT, self.root, wifi=wifi, clock=clock)

    def test_four_host_readings_have_source_and_units(self):
        r=self.run_export()
        rows=r['capabilities']
        shown={i for i,c in rows.items() if c['visible']}
        self.assertEqual(shown,HOST_READOUTS)
        self.assertEqual(len(rows),len(CAT['capabilities']))
        self.assertEqual(rows['power.battery_level']['value'],0)
        self.assertEqual(rows['display.brightness_read']['value'],100)
        self.assertEqual(rows['thermal.sensor']['value'],43.675)
        self.assertTrue(rows['wifi.link']['value'])
        self.assertFalse(r['allows_actions']);self.assertEqual(r['scope'],'host-readonly')
        self.assertEqual(len(h.cards(r)['items']),4)
        for cid in shown:
            self.assertTrue(rows[cid]['source'] and rows[cid]['unit'])
        self.assertNotIn('12:34:',json.dumps(r))
        self.assertNotIn('11111111-',json.dumps(r))
        self.assertIn('+00:00',r['observed_utc'])

    def test_wrong_target_never_runs_optional_query(self):
        def bad(): self.fail('query on unknown target')
        for key,alt in [
            ('etc/os-release','ID=android'),('proc/1/comm','init'),
            ('proc/sys/kernel/osrelease',h.KERNEL+'-old'),
            ('run/rodin-boot-tag','old'),('sys/firmware/devicetree/base/compatible','mediatek,MT6898\0'),
            ('etc/rodin-persist-marker','other'),('proc/sys/kernel/random/boot_id','invalid'),
            ('proc/self/mountinfo','43 1 8:94 /chroot / rw - ext4 /dev/sdc94 rw'),
            ('proc/self/mountinfo','43 1 8:12 / / rw - ext4 /dev/sdc12 rw')]:
            with self.subTest(key=key):
                self.put(key,alt)
                self.assertEqual(h.cards(self.run_export(wifi=bad))['items'],[])
                self.put(key,FILES[key])
        self.put('run/systemd/container','lxc');self.assertEqual(h.cards(self.run_export(wifi=bad))['items'],[])

    def test_untrusted_gpu_camera_charge_audio_never_become_real(self):
        for f,v in {'sys/class/devfreq/gpu/cur_freq':'26000000','sys/class/power_supply/usb/online':'1',
                    'sys/class/power_supply/usb/current_now':'0','sys/class/video4linux/video0/name':'mtk-m2m',
                    'run/pipewire/sink':'auto_null'}.items():
            self.put(f,v)
        rows=self.run_export()['capabilities']
        for cid in ('power.charging','gpu.clock_busy','camera.main','audio.speaker','wifi.internet',
                    'display.brightness','display.panel','gpu.vulkan','thermal.protection'):
            self.assertFalse(rows[cid]['visible']);self.assertIsNone(rows[cid]['value'])
            self.assertIsNone(rows[cid]['source']);self.assertEqual(rows[cid]['state'],'unavailable')

    def test_unknown_versus_sku_absent(self):
        for model,state in [('MT6899','unavailable'),('Redmi Turbo 4','unavailable'),
                            ('POCO X7 Pro Global','unsupported')]:
            self.put('sys/firmware/devicetree/base/model',model+'\0')
            rows=self.run_export()['capabilities']
            self.assertEqual(rows['power.wireless_charge']['state'],state)
            self.assertEqual(rows['usb.native_display']['state'],state)
            self.assertEqual(rows['camera.main']['state'],'unavailable')

    def test_wifi_does_not_read_on_absent_optin_or_nonwireless(self):
        for response,reason in [(None,'link_query_not_requested'),('Not connected.','not_associated'),
            ('Connected to '+LINK,'no_current_native_evidence'),(LINK.replace('wlan0','usb0'),'no_current_native_evidence')]:
            cb=(lambda:response) if response is not None else None
            row=self.run_export(cb)['capabilities']['wifi.link'];self.assertFalse(row['visible']);self.assertEqual(row['reason'],reason)
        p=self.root/'sys/class/net/wlan0/wireless';(p/'test_marker').unlink();p.rmdir()
        self.assertFalse(self.run_export(lambda:self.fail('called iw without wireless interface'))['capabilities']['wifi.link']['visible'])

    def test_invalid_missing_ambiguous_numeric_readings(self):
        for file,new,cid in [('sys/class/leds/lcd-backlight/max_brightness','0','display.brightness_read'),
            ('sys/class/leds/lcd-backlight/brightness','4096','display.brightness_read'),
            ('sys/class/power_supply/bms/capacity','101','power.battery_level'),
            ('sys/class/power_supply/bms/capacity','nan','power.battery_level'),
            ('sys/class/power_supply/bms/capacity','-1','power.battery_level'),
            ('sys/class/thermal/thermal_zone5/temp','-274000','thermal.sensor')]:
            self.put(file,new)
            self.assertFalse(self.run_export()['capabilities'][cid]['visible'])
            self.put(file,FILES[file])
        self.put('sys/class/thermal/thermal_zone6/type','soc_max')
        self.assertFalse(self.run_export()['capabilities']['thermal.sensor']['visible'])
        (self.root/'sys/class/power_supply/bms/capacity').unlink()
        self.assertIsNone(self.run_export()['capabilities']['power.battery_level']['value'])

    def test_only_bms_skips_unrelated_hardware(self):
        real_read = h.read
        def monitor(path, *args):
            self.assertNotIn('thermal',str(path))
            self.assertNotIn('leds',str(path))
            return real_read(path,*args)
        with patch.object(h, 'read', side_effect=monitor):
            r=h.sample(CAT,self.root,only='power.battery_level',wifi=lambda:self.fail('iw not requested'))
        self.assertEqual([c['id'] for c in h.cards(r)['items']],['power.battery_level'])

    def test_stale_generation_and_wrong_clock(self):
        for pair in ([1000,16001],[1000,999]):
            self.assertEqual(h.cards(self.run_export(clock=iter(pair).__next__))['items'],[])
        with patch.object(h,'boot_epoch',side_effect=['before','after']):
            r=self.run_export();self.assertIsNone(r['identity']);self.assertEqual(h.cards(r)['items'],[])

    def test_machine_interface_schemas(self):
        import jsonschema
        validator=jsonschema.Draft202012Validator(h.read_json(h.ROOT/'export.schema.json'),
                                                  format_checker=jsonschema.FormatChecker())
        for report in [self.run_export(),self.run_export(wifi=None)]:
            validator.validate(report);validator.validate(h.cards(report))
        cli=[sys.executable,'-B',str(h.ROOT/'export.py')]
        for args in ([],['--cards']):
            result=subprocess.run(cli+args,capture_output=True,text=True,check=True)
            validator.validate(json.loads(result.stdout))
