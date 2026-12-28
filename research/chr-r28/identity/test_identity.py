import os,tempfile,unittest
from pathlib import Path
from compare_cold_boot import *
class Tests(unittest.TestCase):
 def setUp(self):self.baseline=bytes((i*19+3)&255 for i in range(SIZE))
 def test_match(self):
  r=compare(self.baseline,self.baseline,self.baseline)
  self.assertEqual(r["status"],"EXACT_WINDOW_MATCH");self.assertFalse(r["physical_mode_qualified"]);self.assertFalse(r["independent_acquisition_proven"])
 def test_consistent_different(self):
  a=bytearray(self.baseline);a[0x208]^=1;a[4096]^=1;r=compare(bytes(a),bytes(a),self.baseline)
  self.assertEqual(r["status"],"CONSISTENT_DIFFERENT_WINDOW");self.assertEqual(r["reference_difference_bytes"],2);self.assertEqual(r["difference_regions_4k"],[0,1])
 def test_mismatch(self):
  a=bytearray(self.baseline);a[0]^=1;self.assertEqual(compare(bytes(a),self.baseline,self.baseline)["status"],"INCONSISTENT_CAPTURE")
 def test_size(self):
  for size in (0,16384,32767,32769,65536):
   with self.subTest(size=size),self.assertRaises(ValueError):compare(bytes(size),self.baseline,self.baseline)
 def test_ordinary_files(self):
  with tempfile.TemporaryDirectory() as d:
   a,b=Path(d)/"a",Path(d)/"b";a.write_bytes(self.baseline);b.write_bytes(self.baseline)
   self.assertNotEqual(ordinary_file(a,SIZE)[1],ordinary_file(b,SIZE)[1]);self.assertEqual(ordinary_file(a,SIZE)[0],self.baseline)
 def test_nonfiles(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);q=p/"fifo";os.mkfifo(q);a=p/"link";a.symlink_to(q)
   for x in [p,q,a,Path("/dev/null")]:
    with self.subTest(x=x),self.assertRaises(ValueError):ordinary_file(x)
 def test_modified_archive(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"bad";p.write_bytes(b"wrong archive")
   with self.assertRaises(ValueError):reference(p)
 def test_hardlink_identity(self):
  with tempfile.TemporaryDirectory() as d:
   a,b=Path(d)/"a",Path(d)/"b";a.write_bytes(self.baseline);os.link(a,b);self.assertEqual(ordinary_file(a,SIZE)[1],ordinary_file(b,SIZE)[1])
if __name__=="__main__":unittest.main(verbosity=2)
