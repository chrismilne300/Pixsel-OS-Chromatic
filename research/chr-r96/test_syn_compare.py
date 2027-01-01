import os
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
import syn_compare as s

GOLD=b'<Module name="top" Lut="2" T_Lut="5(2)"><SubModule name="a" Lut="3" T_Lut="3(3)" Bsram="1" T_Bsram="1(1)"/></Module>'
ALT=b'<Module name="top" Lut="2" T_Lut="4(2)"><SubModule name="a" Lut="2" T_Lut="2(2)"/></Module>'

class Tests(unittest.TestCase):
    def test_counts(self):
        a=s.hierarchy(GOLD)
        self.assertEqual(a["top"]["total"]["lut"],5)
        self.assertEqual(a["top"]["direct"]["lut"],2)
    def test_compare(self):
        c=s.compare(s.hierarchy(GOLD),s.hierarchy(ALT))
        self.assertEqual(c["top"]["total_delta"]["lut"],-1)
        self.assertEqual(c["top/a"]["total_delta"]["bsram"],-1)
    def test_bad_counts(self):
        with self.assertRaises(ValueError): s.hierarchy(GOLD.replace(b'5(2)',b'5(3)'))
    def test_bad_xml(self):
        with self.assertRaises(ValueError): s.hierarchy(b'<!DOCTYPE a>'+GOLD)
    def test_zip(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"evidence.zip"
            with ZipFile(p,"w") as z: z.writestr(s.REPORT,GOLD)
            self.assertEqual(s.read_report(p),GOLD)
    @unittest.skipUnless(os.getenv("R95_OWNER_ZIP"),"Owner fixture unavailable")
    def test_owner(self):
        a=s.hierarchy(s.read_report(os.environ["R95_OWNER_ZIP"]))
        self.assertEqual(a["top"]["total"]["bsram"],55)
        self.assertEqual(a["top/u_system_monitor"]["direct"]["lut"],230)
        self.assertEqual(a["top/u_system_monitor/u_uart_packet_wrapper_tx"]["total"]["lut"],517)
        self.assertEqual(a["top/u_cart_xs"]["total"]["lut"],2268)
if __name__=="__main__": unittest.main()
