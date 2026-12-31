"""Host-only regression cases. No LXC, process attach, getprop or device needed."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
import unittest

spec = spec_from_file_location("stage", Path(__file__).with_name("android-native-stage.py"))
m = module_from_spec(spec); spec.loader.exec_module(m)
def android():
    pairs = {"sys.boot_completed": "1", "ro.product.cpu.abilist64": "arm64-v8a",
             "ro.product.cpu.abilist32": ""}
    for pid, name in enumerate(m.CORE_SERVICES, 100):
        pairs["init.svc."+name] = "running"
        pairs["init.svc_debug_pid."+name] = str(pid)
    return pairs

def dump(pairs):
    return "".join(f"[{k}]: [{v}]\n" for k, v in pairs.items()).encode()

class Readiness(unittest.TestCase):
    def setUp(self):
        self.g = m.GuestWindow(); self.boot=(123, "456"); self.p=android()
    def sample(self, t, **kwargs):
        return self.g.sample(t, kwargs.get("boot",self.boot), kwargs.get("p",self.p))
    def test_stable(self):
        self.assertEqual([self.sample(t) for t in (1,3,5,7)], [False,False,False,True])
    def test_reset_on_dropped_property(self):
        for prop in self.p:
            with self.subTest(prop=prop):
                self.g.reset(); self.sample(1); self.sample(4)
                self.assertFalse(self.sample(7,p={k:v for k,v in self.p.items() if k!=prop}))
                self.assertFalse(self.sample(9))
    def test_boot_complete_before_services(self):
        self.p["init.svc.lmkd"]="restarting"
        self.assertFalse(any(self.sample(t) for t in (1,3,5,7)))
    def test_reset_on_service_respawn(self):
        self.sample(1); self.sample(4); self.p["init.svc_debug_pid.lmkd"]="8000"
        self.assertFalse(self.sample(7)); self.assertFalse(self.sample(9))
    def test_reset_on_container_recreation(self):
        self.sample(1); self.sample(4)
        self.assertFalse(self.sample(7,boot=(123,"789")))
    def test_sparse_duplicate_or_backwards_timestamps(self):
        for t in (4,3,9):
            self.g.reset(); self.sample(1); self.sample(4)
            self.assertFalse(self.sample(t)); self.assertFalse(self.sample(t+2))
    def test_duplicate_pid_invalid(self):
        self.p["init.svc_debug_pid.zygote"]=self.p["init.svc_debug_pid.lmkd"]
        self.assertFalse(any(self.sample(t) for t in (1,3,5,7)))
    def test_property_allowlist(self):
        self.p["ignored"]="private"
        self.assertNotIn("ignored",m.guest_snapshot(dump(self.p)))
        self.assertEqual(m.guest_snapshot(dump(android())),android())
    def test_bad_pid_or_duplicate(self):
        for v in ("0","1","-3","fake","10000000"):
            self.p["init.svc_debug_pid.lmkd"]=v
            self.assertNotIn("init.svc_debug_pid.lmkd",m.guest_snapshot(dump(self.p)))
        self.assertEqual(m.guest_snapshot(dump(android())+b"[sys.boot_completed]: [1]\n"),{})
    def test_failed_poll_breaks_streak(self):
        self.sample(1); self.sample(4); self.g.reset(); self.assertFalse(self.sample(7))
if __name__=="__main__":
    unittest.main()
