"""Compose actual SameBoy screenshots with labels outside pixels; no simulated visuals."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
out=Path('evidence')
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
title=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',28)
dims=(480,432);gap=24;top=95;row=480
panels=[('selector','Diagnostic selector'),('live-blocked','Unbound: no list'),('root','Verified synthetic root'),
 ('gb','Verified folder'),('nested','Verified nested folder'),('rom-info','ROM metadata; launch disabled'),
 ('pair-drift','Different reads: no list'),('wrong-reference','Matching wrong data: no list'),('identity-change','Changed session: no list')]
atlas=Image.new('RGB',(3*dims[0]+4*gap,top+3*row+gap),'#131b25')
draw=ImageDraw.Draw(atlas)
draw.text((gap,18),'PIXSEL OS — R21 fixture gate',font=title,fill='#eef6ff')
draw.text((gap,55),'Actual SameBoy CGB compatibility output · 3× pixels · no physical SD access',font=font,fill='#b5ccdf')
for i,(name,label) in enumerate(panels):
 im=Image.open(out/f'R21-FIXTURE-GATE-cgb-{name}.png').convert('RGB')
 assert im.size==dims
 x=gap+(i%3)*(dims[0]+gap);y=top+(i//3)*row
 draw.text((x,y),label,font=font,fill='#eef6ff')
 atlas.paste(im,(x,y+34))
atlas.save(out/'R21-sameboy-atlas.png')
