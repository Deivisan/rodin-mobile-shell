import copy,unittest
import xml.etree.ElementTree as ET
from stage_free import ALLOW, selected
from resolve_lipstick import eligible
T='{http://linux.duke.edu/metadata/common}';R='{http://linux.duke.edu/metadata/rpm}'
def cat():
    root=ET.Element(T+'metadata')
    for n,l in ALLOW.items():
        p=ET.SubElement(root,T+'package')
        for k,v in [('name',n),('arch','aarch64')]:ET.SubElement(p,T+k).text=v
        ET.SubElement(p,T+'location',{'href':f'oss/aarch64/{n}-1.aarch64.rpm'})
        ET.SubElement(p,T+'checksum',{'type':'sha256'}).text='a'*64
        ET.SubElement(ET.SubElement(p,T+'format'),R+'license').text=l
    return root
class Policy(unittest.TestCase):
    def test_exact_set(self):self.assertEqual(set(selected(cat())),set(ALLOW))
    def test_duplicate(self):
        c=cat();c.append(copy.deepcopy(c[0]))
        with self.assertRaises(ValueError):selected(c)
    def test_missing(self):
        c=cat();c.remove(c[0])
        with self.assertRaises(ValueError):selected(c)
    def test_nonoss(self):
        c=cat();c[0].find('{*}location').set('href','non-oss/aarch64/foo.aarch64.rpm')
        self.assertFalse(eligible(c[0]))
        with self.assertRaises(ValueError):selected(c)
    def test_traversal(self):
        c=cat();c[0].find('{*}location').set('href','oss/aarch64/../../non-oss/foo.aarch64.rpm')
        with self.assertRaises(ValueError):selected(c)
    def test_closed_license(self):
        c=cat();c[0].find('{*}format/{*}license').text='Proprietary'
        self.assertFalse(eligible(c[0]))
        with self.assertRaises(ValueError):selected(c)
    def test_other_arch(self):
        c=cat();c[0].find('{*}arch').text='x86_64'
        with self.assertRaises(ValueError):selected(c)
    def test_no_hash(self):
        c=cat();c[0].find('{*}checksum').text=''
        with self.assertRaises(ValueError):selected(c)
if __name__=='__main__': unittest.main()
