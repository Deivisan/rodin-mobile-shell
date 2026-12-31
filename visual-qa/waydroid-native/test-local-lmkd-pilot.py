"""Pure admission tests; no host writes, LXC attach or genuine Android boot."""
import pathlib,runpy,struct,sys,unittest
from unittest.mock import patch
import local_lmkd_pilot as m
# Small structural PIE + strings fixture, NOT an executable candidate.
def stub(interp=b"/system/bin/linker64\0",machine=183):
    payload=bytearray(1024)
    payload[:7]=b"\x7fELF\x02\x01\x01"
    struct.pack_into("<HHIQQQIHHH",payload,16,3,machine,1,256,64,0,0,64,56,3)
    struct.pack_into("<IIQQQQQQ",payload,64,1,5,0,0,0,1024,1024,4096)
    struct.pack_into("<IIQQQQQQ",payload,120,2,6,512,512,512,16,16,8)
    struct.pack_into("<IIQQQQQQ",payload,176,3,4,256,256,256,len(interp),len(interp),1)
    payload[256:256+len(interp)]=interp
    text=b"\0".join(m.MARKERS);payload[600:600+len(text)]=text
    return bytes(payload)
def budget(h,maxval,header="0::/",root="/",fs="cgroup2",events=None):
    return f"{header}\n42 1 0:29 {root} /sys/fs/cgroup rw - {fs} none rw\n{h}\n{maxval}\n0\n".encode()+(events or b"high 0\nmax 0\noom 0\noom_kill 0\n")
class Tests(unittest.TestCase):
    def test_accept_structural_fixture_not_runtime_claim(self):
        self.assertEqual(m.elf(stub())["backend"],"memory.events.local")
    def test_wrong_interpreter_arch_truncation_markers(self):
        fixtures=[stub(b"/lib/ld-linux-aarch64.so.1\0"),stub(machine=62),stub()[:225],stub().replace(m.MARKERS[0],b"X"*len(m.MARKERS[0]))]
        for f in fixtures:
            with self.assertRaises(ValueError):m.elf(f)
    def test_actual_glibc_arm_binary_rejected(self):
        if len(sys.argv)>1:
            self.fail("unittest argv not trimmed")
        candidate_file=REAL
        if candidate_file:
            with self.assertRaises(ValueError):m.elf(candidate_file.read_bytes())
    def test_budget_not_ancestor_limit_or_unbounded(self):
        H,M=str(512*m.MIB),str(768*m.MIB)
        self.assertEqual(m.limits(H,M,str(640*m.MIB),str(896*m.MIB),"0"),(int(H),int(M)))
        for a in [(H,M,H,M,"0"),(H,M,"max","max","0"),(H,M,str(640*m.MIB),str(896*m.MIB),"max"),
                  ("-1",M,str(640*m.MIB),str(896*m.MIB),"0")]:
            with self.assertRaises(ValueError):m.limits(*a)
        c=m.config(int(H),int(M));self.assertEqual(len(c),3);self.assertFalse(any(".container.inner" in x for x in c))
    def test_guest_readback_rejects_wrong_mount_and_path(self):
        self.assertEqual(m.guest_budget(budget(16,32),16,32)["high"],0)
        for raw in (budget(16,32,header="0::/apps"),budget(16,32,root="/neighbor"),
                    budget(16,32,fs="tmpfs"),budget(16,"max"),
                    budget(16,32,events=b"high 0\nhigh 1\nmax 0\noom 0\noom_kill 0\n"),
                    budget(16,32,events=b"high 0\nmax 0\noom 0\n")):
            with self.assertRaises(ValueError):m.guest_budget(raw,16,32)
    def test_original_entry_did_not_select_stock_fallback(self):
        s=pathlib.Path(__file__).with_name("android-native-stage.py").read_text()
        self.assertIn("guest_lmkd_override_sha=",s)
        self.assertIn('entry(candidate,"system/bin/lmkd","none","bind,ro")',s)
        self.assertIn('"running_guest_lmkd_not_candidate"',s)
        self.assertIn('cfg.extend(lm.config(high,maximum))',s)
        self.assertNotIn('Path("/proc/pressure',s)
REAL=pathlib.Path(sys.argv.pop(1)) if len(sys.argv)>1 else None
if __name__=="__main__":unittest.main()
