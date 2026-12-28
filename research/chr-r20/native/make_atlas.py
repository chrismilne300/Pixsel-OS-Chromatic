"""Composite actual 3x nearest-neighbor screenshot pixels; labels outside screenshots."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
out=Path('evidence')
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
title=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',28)
dims=(480,432);gap=24;top=95;row=480
atlas=Image.new('RGB',(3*dims[0]+4*gap,top+2*row+gap), '#131b25')
draw=ImageDraw.Draw(atlas)
draw.text((gap,18),'PIXSEL OS — R20 synthetic 08E5 handoff',font=title,fill='#eef6ff')
draw.text((gap,55),'Actual SameBoy CGB output · 3× pixels · emulator fixture only',font=font,fill='#b5ccdf')
panels=[('root','Root directory'),('gb','GB directory'),('nested','Nested directory'),('rom-info','ROM metadata (launch disabled)'),('return','Return to root')]
for i,(name,label) in enumerate(panels):
    im=Image.open(out/f'R20-OVERLAY-cgb-{name}.png').convert('RGB')
    assert im.size==dims
    x=gap+(i%3)*(dims[0]+gap); y=top+(i//3)*row
    draw.text((x,y),label,font=font,fill='#eef6ff')
    atlas.paste(im,(x,y+34))
draw.text((gap+2*(dims[0]+gap),top+row+100),'Synthetic FAT32 sectors',font=font,fill='#b5ccdf')
draw.text((gap+2*(dims[0]+gap),top+row+140),'No hardware access',font=font,fill='#b5ccdf')
draw.text((gap+2*(dims[0]+gap),top+row+180),'No cartridge or serial writes',font=font,fill='#b5ccdf')
atlas.save(out/'R20-sameboy-atlas.png')
