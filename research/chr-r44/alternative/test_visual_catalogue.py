"""Offline tests using synthetic text, not actual Chromatic or Kaico captures."""
import os
from pathlib import Path
import tempfile
import unittest
from PIL import Image, ImageDraw, ImageFont
from visual_catalogue import inspect_frames, luminance, parse_lines, read_saved

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

def frame(w,h,names=("DEMO.GB","PIXSEL.GBC")):
    base=Image.new("L",(160,144),235)
    draw=ImageDraw.Draw(base)
    font=ImageFont.truetype(FONT,11)
    for i,name in enumerate(names):
        draw.text((8,14+17*i),name,font=font,fill=16)
    raw=bytearray(w*h*2)
    raw[::2]=base.resize((w,h),Image.Resampling.NEAREST).tobytes()
    raw[1::2]=bytes([128])*(w*h)
    return bytes(raw)

def tsv(lines):
    return "level\tpage_num\tblock_num\tpar_num\tline_num\tconf\ttext\n"+"".join(f"5\t1\t1\t1\t{i}\t{c}\t{s}\n" for i,(s,c) in enumerate(lines))

class TestVisual(unittest.TestCase):
    def test_real_ocr_native_saved_frame(self):
        im=frame(160,144)
        result=inspect_frames([im]*3,160,144,(0,0,160,144))
        self.assertEqual([x["label"] for x in result["visible_text"]],["DEMO.GB","PIXSEL.GBC"])
        self.assertEqual(result["distinct_frame_digests"],1)
        for flag in ("freshness_verified","live_device_verified","filesystem_verified","complete_directory_verified","rom_bytes_verified","transfer_allowed"):
            self.assertFalse(result[flag])
    def test_real_ocr_double_saved_frame(self):
        im=frame(320,288)
        result=inspect_frames([im]*3,320,288,(0,0,320,288))
        self.assertEqual([x["label"] for x in result["visible_text"]],["DEMO.GB","PIXSEL.GBC"])
    def test_mismatched_frame_labels(self):
        frames=[frame(160,144),frame(160,144),frame(160,144,("OTHER.GBC",))]
        values=iter([tsv([("DEMO.GB",99)]),tsv([("DEMO.GB",99)]),tsv([("OTHER.GBC",99)])])
        with self.assertRaisesRegex(ValueError,"no stable"):
            inspect_frames(frames,160,144,(0,0,160,144),recognizer=lambda _:next(values))
    def test_extension_requires_complete_and_safe(self):
        self.assertEqual(parse_lines(tsv([("GAME.GB",98),("GAME.G",99),("../BAD.GB",99),("BAD..GB",99),("BAD.GBA",99)])),("GAME.GB",))
    def test_low_and_nonfinite_confidence(self):
        self.assertEqual(parse_lines(tsv([("GAME.GB",74),("TEST.GBC",float("nan"))])),())
    def test_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            parse_lines(tsv([("GAME.GB",95),("game.gb",95)]))
    def test_partial_and_unsupported_frame(self):
        with self.assertRaises(ValueError): luminance(bytes(12),160,144)
        with self.assertRaises(ValueError): luminance(bytes(12),3,2)
    def test_bounds_and_count(self):
        im=frame(160,144)
        with self.assertRaises(ValueError): inspect_frames([im]*2,160,144,(0,0,160,144))
        with self.assertRaises(ValueError): inspect_frames([im]*3,160,144,(0,0,161,144))
    def test_regular_frame_symlink_and_fifo(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            p=base/"frame.raw"; data=frame(160,144); p.write_bytes(data)
            self.assertEqual(read_saved(p,len(data)),data)
            q=base/"symlink"; q.symlink_to(p)
            r=base/"fifo"; os.mkfifo(r)
            for suspect in (q,r):
                with self.assertRaises(ValueError): read_saved(suspect,len(data))

if __name__=="__main__":
    unittest.main(verbosity=2)
