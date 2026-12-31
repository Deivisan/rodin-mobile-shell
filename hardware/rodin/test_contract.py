import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

H = Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("rodin_capabilities_presentation_v1", H/"presentation.py")
p=importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
CAT=p.read_json(H/"catalog.json")
SAMPLE=p.read_json(H/"example.json")
WIFI="wifi.link"
KIND="native"


def fresh():
    s=copy.deepcopy(SAMPLE)
    s["observations"][WIFI]["origin"]=KIND
    return s


def item(s, cid=WIFI, epoch="synthetic-demo", now=1000):
    return next(i for i in p.classify(CAT,s,now_ms=now,epoch=epoch) if i["id"]==cid)


class ContractFixtures(unittest.TestCase):
    def test_schema_and_real_catalog(self):
        # CI/test-only; adapters and command above remain stdlib-only.
        import jsonschema
        schema=p.read_json(H/"catalog.schema.json")
        jsonschema.Draft202012Validator.check_schema(schema)
        jsonschema.Draft202012Validator(schema,format_checker=jsonschema.FormatChecker()).validate(CAT)
        p.validate_references(CAT)

    def test_no_catalog_entry_is_live_by_default(self):
        self.assertFalse(any(i["show"] for i in p.classify(CAT,SAMPLE,now_ms=1000,epoch="synthetic-demo")))

    def test_valid_on_matching_identity(self):
        self.assertTrue(item(fresh())["show"])

    def test_all_session_boundaries(self):
        for key,value in (("platform","android-chroot"),("platform","sailfish"),("kernel_base","7.3.0"),("cohort_tag","old"),("soc","other"),("codename","other")):
            with self.subTest(key=key,value=value):
                s=fresh();s["identity"][key]=value
                self.assertFalse(item(s)["show"])
        for key,value in (("epoch","previous"),("seat","virtual")):
            with self.subTest(key=key):
                s=fresh();s[key]=value;self.assertFalse(item(s)["show"])

    def test_expired_and_future(self):
        self.assertTrue(item(fresh(),now=16_000)["show"])
        self.assertFalse(item(fresh(),now=16_001)["show"])
        self.assertFalse(item(fresh(),now=999)["show"])
        for v in (True,False,-1,None,"1000",1.2,float("nan")):
            with self.subTest(v=v):
                s=fresh();s["observations"][WIFI]["observed_ms"]=v
                self.assertFalse(item(s)["show"])

    def test_wrong_provenance_or_reused_sample(self):
        for key,val in (("origin","android"),("origin","fixture"),("origin","virtual"),("origin","product-spec"),("epoch","old")):
            with self.subTest(key=key,val=val):
                s=fresh();s["observations"][WIFI][key]=val;self.assertFalse(item(s)["show"])

    def test_no_truthy_facts(self):
        for v in (False,1,"true",[],None):
            s=fresh();s["observations"][WIFI]["facts"]["association_verified"]=v
            self.assertFalse(item(s)["show"])
        for shape in (None,[],{},123,"OK"):
            s=fresh();s["observations"]=shape;self.assertFalse(item(s)["show"])

    def test_static_blocks_override_any_positive_snapshot(self):
        for c in CAT["capabilities"]:
            if c["native_status"]=="pass":
                continue
            with self.subTest(cid=c["id"]):
                s=fresh()
                s["observations"][c["id"]]={"origin":KIND,"epoch":s["epoch"],"observed_ms":1000,"facts":dict.fromkeys(c["require"],True)}
                self.assertFalse(item(s,c["id"])["show"])

    def test_only_two_manufacturer_negatives_and_only_named_product(self):
        absent={c["id"] for c in CAT["capabilities"] if c["native_status"]=="unsupported"}
        self.assertEqual(absent,{"usb.native_display","power.wireless_charge"})
        for cid in absent:
            s=fresh();self.assertEqual(item(s,cid)["reason"],"absent_by_design")
            s["identity"]["product"]="redmi-turbo-4-cn";self.assertEqual(item(s,cid)["reason"],"unknown_variant")
        s=fresh();del s["identity"]["product"]
        self.assertEqual(item(s,"input.fod")["reason"],"unverified")
        self.assertEqual(item(s,"nfc.reader")["reason"],"unknown_variant")

    def test_fake_gpu_audio_camera_and_charge_never_show(self):
        for cid,raw in (("gpu.clock_busy",{"devfreq":26000000}),("audio.speaker",{"node":"auto_null"}),
                        ("camera.main",{"video0":True}),("power.charging",{"online":1}),
                        ("sensors.orientation",{"iio_devices":4})):
            s=fresh();s["observations"][cid]={"origin":"native","epoch":s["epoch"],"observed_ms":1000,"facts":raw}
            self.assertFalse(item(s,cid)["show"])

    def test_corrupt_catalogue(self):
        for op in ("duplicate","missing","android","unsupported"):
            c=copy.deepcopy(CAT);v=c["capabilities"][0]
            if op=="duplicate": c["capabilities"].append(v)
            elif op=="missing":v["sources"]=["oops"]
            elif op=="android": v["sources"]=["parts"]
            else:v.update(scope="soc",native_status="unsupported",sources=["faq"])
            with self.assertRaises((KeyError,ValueError)):p.validate_references(c)

    def test_no_malformed_or_duplicate_json(self):
        for value in ('{"x":true,"x":false}',"NaN","Infinity","-Infinity"):
            with tempfile.TemporaryDirectory() as temp:
                path=Path(temp)/"s.json";path.write_text(value)
                with self.assertRaises(ValueError):p.read_json(path)

    def test_numeric_and_session_arguments(self):
        for now,epoch in ((True,"x"),(-1,"x"),(0,""),(0,None)):
            with self.assertRaises(ValueError):item(fresh(),now=now,epoch=epoch)

    def test_cli_entrypoint_offline(self):
        args=[sys.executable,"-B",str(H/"presentation.py"),str(H/"example.json"),"--epoch","synthetic-demo","--now-ms","1000"]
        r=subprocess.run(args,check=True,capture_output=True,text=True);out=json.loads(r.stdout)
        self.assertTrue(out["reference_only"]);self.assertFalse(out["authorizes_actions"])
        self.assertEqual(len(CAT["capabilities"]),len(out["presentation"]))
        self.assertFalse(any(x["show"] for x in out["presentation"]))
        self.assertEqual(subprocess.run(args[:-1]+["-2"],capture_output=True).returncode,2)


if __name__=="__main__":
    unittest.main()
