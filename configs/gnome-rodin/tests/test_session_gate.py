import copy
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

FILE=pathlib.Path(__file__).resolve().parents[1]/'acceptance/session-gate.py'
spec=importlib.util.spec_from_file_location('gate',FILE)
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
env={'schema':gate.SCHEMA,'kind':'artifact','artifact_sha256':'a'*64,'files':{k:'b'*64 for k in gate.FILES}}
ds=['DSI-1','_','_','_']
mode=['full',1220,2712,60,3,[3],{'is-current':True}]
display=[1,[[ds,[mode],{'is-builtin':True}]],[[0,0,3,0,True,[ds],{}]],{'layout-mode':1}]
session=dict(schema=gate.SCHEMA,kind='session',qualifies_physical=True,session_tag='1'*24,
    artifact_sha256='2'*64,display=gate.display_evidence(display),
    checks={**{k:True for k in gate.REQUIRED},'gdm_owner':True},utc='2026-12-31T01:02:03+00:00')
after={**session,'utc':'2026-12-31T01:12:30+00:00'}
mark=lambda k,s='pass':k+':'+s+':'+'3'*64


class TestGate(unittest.TestCase):
    def test_dsi_required(self):
        self.assertEqual(gate.display_evidence(display)['expected_logical_px'],[407,904])
        for change in ('virt','wrongmode','two','mirror','rotated','notinternal','unselected','physical-layout'):
            st=copy.deepcopy(display)
            if change=='virt': st[1][0][0][0]='Meta-0'
            if change=='wrongmode': st[1][0][1][0][1]=1080
            if change=='two': st[2].append(st[2][0])
            if change=='mirror': st[2][0][5].append(ds)
            if change=='rotated': st[2][0][3]=1
            if change=='notinternal': st[1][0][2]['is-builtin']=False
            if change=='unselected': st[1][0][1][0][6].clear()
            if change=='physical-layout': st[3]['layout-mode']=2
            self.assertIsNone(gate.display_evidence(st),change)

    def test_announced_scale_and_geometry(self):
        for bad in (.25,999,3.125,True,float('nan'),float('inf')):
            st=copy.deepcopy(display); st[2][0][2]=bad
            self.assertIsNone(gate.display_evidence(st),bad)
        st=copy.deepcopy(display); st[2][0][2]=3.125; st[1][0][1][0][5]=[3,3.125]
        self.assertEqual(gate.display_evidence(st)['expected_logical_px'],[390,868])
        for bad in (None,{},dict(session['display'],expected_logical_px=[1,3]),
                    dict(session['display'],scale=True),dict(session['display'],native_px=[1080,2400]),
                    dict(session['display'],announced_scales=[4]),dict(session['display'],announced_scales=None)):
            with self.assertRaises(ValueError):
                gate.review(dict(session,display=bad),dict(after,display=bad,lock_hint_cycle=True),
                            [mark(k) for k in gate.CASES])

    def test_expected_not_observed_viewport(self):
        st=copy.deepcopy(display); st[2][0][2]=2.75; st[1][0][1][0][5]=[2.75]
        result=gate.display_evidence(st)
        self.assertEqual(result['expected_logical_px'],[444,986])
        self.assertNotIn('logical', result)
        self.assertEqual(result['viewport'], {'state':'NOT_OBSERVED','logical_px':None,'source':None})
        self.assertEqual(result['output_connector'],'DSI-1')
        self.assertEqual((result['transform'],result['layout_mode']),(0,1))
        self.assertEqual(result['layout_mode_source'],'DISPLAYCONFIG')
        unspecified=copy.deepcopy(st); unspecified[3].clear()
        self.assertEqual(gate.display_evidence(unspecified)['layout_mode_source'],'DEFAULT_IF_UNSPECIFIED')
        # Synthetic viewport supplied to the shared projection to expose the
        # rounding distinction. It is not measured by this gate or on the panel.
        module=FILE.parents[3]/'hardware/rodin/panel_geometry.py'
        geo_spec=importlib.util.spec_from_file_location('geometry',module)
        geo=importlib.util.module_from_spec(geo_spec);geo_spec.loader.exec_module(geo)
        profile=json.loads(geo.PROFILE.read_text())
        projected=geo.project(profile,board=profile['board'],output='internal',
                              panel=[1220,2712],logical=[444,986],clockwise=0)
        import math
        self.assertEqual(projected,{'state':'projected','rect_logical':[207,0,237,38]})
        self.assertEqual(math.ceil(profile['cutout_envelope_xyxy_px'][2]/2.75),236)
        # Nothing upgrades the synthetic viewport into a capture.
        for bad in (dict(result,viewport={'state':'OBSERVED','logical_px':[444,986],'source':'fixture'}),
                    dict(result,output_connector='Meta-0'),dict(result,transform=1),
                    dict(result,layout_mode=2),dict(result,layout_mode_source='measured'),dict(result,logical=[444,986])):
            self.assertFalse(gate.valid_display(bad))

    def test_legacy_receipts_and_same_output(self):
        legacy={k:session['display'][k] for k in ('scale','announced_scales','native_px')}
        legacy['logical']=session['display']['expected_logical_px']
        first=dict(session,display=legacy); last=dict(after,display=legacy)
        reviewed=gate.review(first,dict(last,lock_hint_cycle=True),[mark(k) for k in gate.CASES])
        self.assertTrue(reviewed['complete'])
        ev=reviewed['display_evidence']
        self.assertEqual(ev['expected_logical_px'],legacy['logical'])
        self.assertEqual(ev['output_identity'],'UNRECORDED_LEGACY')
        self.assertEqual(ev['geometry_acceptance'],'NOT_OBSERVED')
        self.assertIsNone(ev['viewport']['logical_px'])
        with self.assertRaises(ValueError): gate.review(first,after,[])
        with self.assertRaises(ValueError):
            gate.review(session,dict(after,display=dict(session['display'],output_connector='DSI-2')),[])
        reviewed=gate.review(session,dict(after,lock_hint_cycle=True),[mark(k) for k in gate.CASES])
        self.assertTrue(reviewed['complete'])
        self.assertEqual(reviewed['display_evidence']['output_identity'],'MATCHED_DISPLAYCONFIG')
        self.assertEqual(reviewed['display_evidence']['geometry_acceptance'],'NOT_OBSERVED')
        self.assertIsNone(reviewed['display_evidence']['viewport']['logical_px'])

    def test_owner_and_caller_logind_binding(self):
        self.assertEqual(gate.bound_session(lambda pid:'/session/c17',3,7),'/session/c17')
        self.assertIsNone(gate.bound_session({3:'/session/c17',7:'/session/c18'}.get,3,7))
        self.assertIsNone(gate.bound_session({3:'/session/c17'}.get,3,7))
        self.assertIsNone(gate.bound_session(lambda pid:'/',3,7))
        # Unknown owner binding is not inferred from the caller's active seat.
        wrong=dict(after,checks={**after['checks'],'same_logind_session':False})
        with self.assertRaises(ValueError): gate.review(session,wrong,[])

    def test_wrong_session_does_not_probe(self):
        with patch.dict(os.environ,{'XDG_CURRENT_DESKTOP':'KDE'},clear=True):
            r=gate.capture(env)
        self.assertFalse(r['qualifies_physical']);self.assertNotIn('display',r)
        self.assertTrue(all(t=='NOT_TESTED' for t in r['physical_tests'].values()))
        with self.assertRaises(ValueError): gate.capture(dict(env,files={}))
        with self.assertRaises(ValueError): gate.capture(env,120)

    def test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            t=pathlib.Path(d)/'test.tar';z=t.with_suffix('.zst')
            with tarfile.open(t,'w') as out:
                for k in gate.FILES:
                    info=tarfile.TarInfo('./'+k);info.size=3;out.addfile(info,io.BytesIO(b'ARM'))
            subprocess.run(['zstd','-q',str(t),'-o',str(z)],check=True)
            result=gate.fingerprint(z);gate.validate_ref(result)
            self.assertEqual(result['missing'],[])
            self.assertEqual(result['artifact_sha256'],hashlib.sha256(z.read_bytes()).hexdigest())
            self.assertEqual(set(result['files'].values()),{hashlib.sha256(b'ARM').hexdigest()})

    def test_review_not_software_pass(self):
        partial=gate.review(session,after,[mark('home-and-grid')])
        self.assertFalse(partial['complete'])
        self.assertEqual(partial['physical_tests']['home-and-grid']['result'],'OPERATOR_PASS')
        self.assertEqual(partial['physical_tests']['lock-and-return']['result'],'NOT_TESTED')
        with self.assertRaises(ValueError): gate.review(session,after,[mark('lock-and-return')])
        complete=gate.review(session,dict(after,lock_hint_cycle=True),[mark(k) for k in gate.CASES])
        self.assertTrue(complete['complete'])

    def test_cross_run_stale_and_invalid(self):
        for other in [dict(after,session_tag='0'*24),dict(after,artifact_sha256='0'*64),
                      dict(after,qualifies_physical=False),dict(after,utc=session['utc']),
                      dict(after,checks={}),dict(after,display={'scale':2})]:
            with self.assertRaises(ValueError): gate.review(session,other,[])
        for marks in [[mark('home-and-grid')]*2, ['foo:pass:abc'],[mark('osk-text-in-gtk-and-terminal','maybe')]]:
            with self.assertRaises(ValueError): gate.review(session,after,marks)

if __name__=='__main__': unittest.main()
