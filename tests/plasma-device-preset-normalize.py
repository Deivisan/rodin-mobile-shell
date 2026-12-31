#!/usr/bin/env python3
import importlib.util
from pathlib import Path
p=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('normalizer',p/'tools/plasma-device-preset-normalize.py'); m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
fixture=(p/'configs/plasma-mobile-device-presets/xiaomi,rodin.conf').read_text()
for scale,height,padding,center in [('2.5','40.8','22.4','31.2'),('3','34','18.667','26'),('3.125','32.64','17.92','24.96')]:
 out=m.normalize(fixture,scale,'1',True)
 assert f'statusBarHeight={height}' in out and f'leftPadding={padding}' in out and f'centerSpacing={center}' in out
# Already normalized by KScreen: no second divide.
assert m.normalize(fixture,'3.125','3.125',True)==fixture
assert m.normalize(fixture,'3.125','3.125',False)==fixture
# No other config groups or unsupported values altered, orientation preserved.
text='[Device]\nname=Test\nleftPadding=56\n[Panels][Left]\nstatusBarHeight=102 # physical\nnavigationPanelHeight=-1\n[Other]\nleftPadding=56\n'
out=m.normalize(text,'2.5','1',True)
assert 'name=Test\nleftPadding=56' in out and 'statusBarHeight=40.8 # physical' in out and 'navigationPanelHeight=-1' in out and '[Other]\nleftPadding=56' in out
for parent,child,nested in [('0','1',True),('NaN','1',True),('3.125','1',False)]:
 try: m.normalize(fixture,parent,child,nested)
 except ValueError: pass
 else: raise AssertionError('invalid or native mismatch accepted')
print('PASS: 3 measured scales, matched native/nested no-op, grouped orientation, deny invalid scales and native mismatch')
