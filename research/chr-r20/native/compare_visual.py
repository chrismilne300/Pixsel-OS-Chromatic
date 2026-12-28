"""Verify relocated R20 native output matches existing R19 paired fixture pixels."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageChops
ref=Path(sys.argv[1]); output=Path('evidence')
records={}
for new in sorted(output.glob('R20-OVERLAY-*.png')):
    if new.name.endswith('-return.png'): continue # R19 did not capture this step
    old=ref/new.name.replace('R20-OVERLAY-','PXR19P-')
    a=Image.open(new).convert('RGB');b=Image.open(old).convert('RGB')
    same=a.size==b.size and ImageChops.difference(a,b).getbbox() is None
    records[new.name]={'pixel_equal':same, 'new_sha256':hashlib.sha256(new.read_bytes()).hexdigest(), 'reference_sha256':hashlib.sha256(old.read_bytes()).hexdigest()}
    assert same,new.name
assert len(records)==14,len(records)
(output/'visual-comparison.json').write_text(json.dumps(records,indent=2)+'\n')
print(f'{len(records)} R20 screenshots pixel-identical to R19 paired fixture.')
