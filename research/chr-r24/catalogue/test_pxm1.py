import unittest
from pxm1 import *
class Tests(unittest.TestCase):
    def test_valid(self):
        cases=[[],[('DEMO.GB',32768,'TITLE')],[('X.GBC',1,'A'*32)]]
        for rows in cases:self.assertEqual(unpack(pack(rows)),rows)
        rows=[('DEMO.GB',1,'GB'),('DEMO.GBC',1,'GBC'),('FOO~1.GBC',1,'NAME'),('FOO~2.GBC',1,'NAME')]
        self.assertEqual(unpack(pack(rows)),rows)
        self.assertEqual(pack(rows),pack(list(reversed(rows))))
        self.assertEqual(len(pack(rows)),16+48*len(rows))
        cap=[(f'GAME{i:04}.GB',i+1,'SAME TITLE') for i in range(256)]
        self.assertEqual(unpack(pack(cap)),cap)
    def test_invalid(self):
        for x in [
          [('foo.gb',1,'VALID')],[('FOO.SAV',1,'A')],[('TOOLONG99.GB',1,'A')],
          [('A.GB',0,'A')],[('A.GB',1,' A')],[('A.GB',1,'A ')],
          [('A.GB',1,'a')],[('A.GB',1,'Å')],[('A.GB',1,'A/B')],
          [('A.GB',1,'A'*33)],[('A.GB',1,'')],[('A.GB',1,'A'),('A.GB',2,'B')]]:
            with self.assertRaises(ValueError):pack(x)
        good=pack([('A.GB',1,'A')])
        for bad in [good[:-1],good+b'\0',good[:12]+b'\0'*4+good[16:],b'BAD!'+good[4:]]:
            with self.assertRaises(ValueError):unpack(bad)
if __name__=='__main__':unittest.main(verbosity=2)
