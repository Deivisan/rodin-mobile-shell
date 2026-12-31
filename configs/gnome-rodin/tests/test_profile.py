import copy, importlib.util, json, pathlib, unittest, xml.etree.ElementTree as ET, sys
P=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("display",P/"rodin-display.py");mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
spec=['DSI-1','vendor','model','']
mode=['id',1220,2712,60,3,[2.5,2.75,3,3.125],{'is-current':True}]
state=[42,[[spec,[mode],{'is-builtin':True}]],[[0,0,3,0,True,[spec],{}]],{'layout-mode':1}]
class Display(unittest.TestCase):
 def test_read_only(self):
    actual=mod.plan(state)
    self.assertEqual(actual['chosen'],3.125);self.assertEqual(actual['top'],33)
 def test_nearest_supported(self):
    st=copy.deepcopy(state);st[1][0][1][0][5]=[2.5,2.75,3]
    self.assertEqual(mod.plan(st)['chosen'],3)
 def test_no_scale(self):
    st=copy.deepcopy(state);st[1][0][1][0][5]=[]
    with self.assertRaises(ValueError):mod.plan(st)
 def test_invalid_target(self):
    for s in (float('nan'),0,-1,float('inf')):
      with self.assertRaises(ValueError):mod.plan(state,s)
 def test_external(self):
    for conn in ('DP-1','eDP-1','Meta-0','Virtual-1'):
      st=copy.deepcopy(state);st[1][0][0][0]=conn
      with self.assertRaises(ValueError):mod.plan(st)
 def test_other_layout(self):
    st=copy.deepcopy(state);st[-1]['layout-mode']=2
    with self.assertRaises(ValueError):mod.plan(st)
 def test_no_mirror_rotate_second_output(self):
    st=copy.deepcopy(state);st[2][0][5].append(spec)
    with self.assertRaises(ValueError):mod.plan(st)
    st=copy.deepcopy(state);st[2][0][3]=2
    with self.assertRaises(ValueError):mod.plan(st)
    st=copy.deepcopy(state);st[2].append(st[2][0])
    with self.assertRaises(ValueError):mod.plan(st)
 def test_picker_asset_matches(self):
    xml=ET.parse(P/'assets/gnome-rodin-backgrounds.xml')
    self.assertEqual(pathlib.Path(xml.findtext('.//filename')).name,'horizonte.svg')
    root=ET.parse(P/'assets/horizonte.svg').getroot();self.assertEqual(root.attrib['viewBox'],'0 0 1220 2712')
if __name__=='__main__':unittest.main()
