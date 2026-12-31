"""Run the actual prepared helper on fixture files; never inspect a connected phone."""
import importlib.util
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

P = Path(__file__).resolve().parents[1]
A = P.parents[1] / 'visual-qa/omarchy-native-gallery-adapter'
UP = os.getenv('RODIN_OMARCHY_UPSTREAM')
QT = os.getenv('RODIN_QMLTESTRUNNER')


@unittest.skipUnless(UP, 'requires pinned donor')
class AboutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.out = Path(cls.tmp.name) / 'out'
        subprocess.run([sys.executable, P/'prepare.py', UP, cls.out], check=True)
        cls.base = cls.out / 'overlay/mobile'
        spec = importlib.util.spec_from_file_location('rodin_about', cls.base/'about.py')
        cls.about = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.about)

    def test_slot_requires_exact_arguments_and_consensus(self):
        p = self.about.slot_from_cmdline
        self.assertEqual(p('androidboot.slot=b androidboot.slot_suffix=_b'), 'b')
        self.assertEqual(p('androidboot.slot_suffix=_a'), 'a')
        for text in ('rootslot_b', 'notslot=a', 'xandroidboot.slot=b',
                     'androidboot.slot_suffix=_a androidboot.slot=b',
                     'androidboot.slot_suffix=_b androidboot.slot=',
                     'root=/dev/slot_a', 'androidboot.slot_suffix=_ba'):
            with self.subTest(text=text):
                self.assertEqual(p(text), '')

    def test_native_and_nonrodin_reports(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            proc, etc, dt = (root/n for n in ('proc', 'etc', 'dt'))
            (proc/'sys/kernel').mkdir(parents=True); etc.mkdir(); dt.mkdir()
            (proc/'cmdline').write_text('androidboot.slot_suffix=_a androidboot.serialno=SENSITIVE')
            (proc/'sys/kernel/hostname').write_text('fixture')
            (etc/'os-release').write_text('PRETTY_NAME="Arch fixture"')
            (dt/'model').write_bytes(b'Fixture\0')
            args = dict(proc=proc, etc=etc, dt=dt, state=root/'state', uname='fixture-kernel')
            for token, expected in [(b'xiaomi,rodin-x\0', ''), (b'mediatek,mt6899\0xiaomi,rodin\0','a')]:
                (dt/'compatible').write_bytes(token)
                args['board_probe'] = lambda p: bool(expected)
                data = self.about.main([], **args)
                self.assertEqual((data['source'],data['kernel'],data['slot']), ('runtime','fixture-kernel',expected))
                self.assertEqual(data['model'], 'Fixture' if expected else '')
                text = self.about.main(['report'], **args)['text']
                self.assertIn('fixture-kernel', text); self.assertNotIn('SENSITIVE', text)
                self.assertFalse({'imei','serial'} & set(data))

    def test_gallery_receipt_not_labels(self):
        export = runpy.run_path(str(A/'bin/omarchy-mobile-about'))['export']
        stale = {'model':'POCO X7 Pro', 'hostname':'Rodin virtual QA', 'kernel':'fixture'}
        self.assertFalse(export(stale)['available']); self.assertFalse(export(stale,True)['available'])
        observed = {**stale,'source':'rodin-private-virtual'}
        self.assertNotIn('model',export(observed));self.assertIsNone(export(observed)['slot'])
        report = export(observed,True)['text']
        self.assertIn('Kernel do host (uname): fixture',report);self.assertNotIn('POCO',report)
        self.assertFalse(export({**observed,'kernel':''},True)['available'])

    @unittest.skipUnless(QT, 'requires QtTest runner')
    def test_qt_report_guards(self):
        # Actual JS functions from AboutPage, not a duplicate implementation.
        src = (self.base/'kit/AboutPage.qml').read_text()
        src = src[src.index('    function acceptSnapshot'):src.index('    function refresh')]
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t/'tst_about.qml').write_text('import QtQuick\nimport QtTest\nTestCase {\nname:"AboutRuntime"\n' + src + """
    function test_stale_snapshot() {
        verify(!acceptSnapshot(0, '{"available":true,"model":"POCO"}').available);
        verify(!acceptSnapshot(1, '{"available":true,"source":"runtime"}').available);
        verify(acceptSnapshot(0, '{"available":true,"source":"rodin-private-virtual"}').available);
    }
    function test_copy_fails_closed() {
        for (const data of ['{}','null','bad','{"available":true,"text":" "}','{"available":false,"text":"old"}'])
            compare(reportPayload(0,data), "");
        compare(reportPayload(1,'{"available":true,"text":"old"}'),"");
        compare(JSON.parse(reportPayload(0,'{"available":true,"text":"fresh"}')).text,"fresh");
    }
}""")
            runtime = t/'run'; runtime.mkdir(mode=0o700)
            env = {**os.environ, 'XDG_RUNTIME_DIR':str(runtime),'XDG_CACHE_HOME':str(t/'cache'),'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software'}
            subprocess.run([QT,'-input',str(t),'-o','-,txt'],cwd=t,env=env,check=True,timeout=45)
