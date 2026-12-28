from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
p=Path('evidence')
names=[('PXR19F-cgb-root','1. ROOT - CATALOGUE'),('PXR19F-cgb-gb','2. GB FOLDER'),('PXR19F-cgb-nested','3. NESTED FOLDER'),('PXR19F-cgb-gbc-page1','4. GBC PAGE 1/2'),('PXR19F-cgb-gbc-page2','5. GBC PAGE 2/2'),('PXR19F-cgb-rom-info','6. FILE METADATA'),('PXR19F-cgb-wrap','7. SELECTION WRAP'),('PXR19B-cgb-blocked','8. REAL SD NOT READY')]
fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
font=ImageFont.truetype(fontpath,20);title=ImageFont.truetype(fontpath,26)
atlas=Image.new('RGB',(1536,1490),'#171e29');d=ImageDraw.Draw(atlas)
d.text((25,18),'PIXSEL OS CHR-R19  |  Native SameBoy CGB captures, 3×',font=title,fill='white')
d.text((25,56),'Panels 1–7: synthetic FAT32 metadata, not a live Kaico. Panel 8: blocked hardware backend.',font=font,fill='#b8c7d6')
for i,(name,label) in enumerate(names):
    x=24+(i%3)*504;y=93+(i//3)*462
    d.text((x,y),label,font=font,fill='#f1f4f7')
    atlas.paste(Image.open(p/(name+'.png')).convert('RGB'),(x,y+27))
atlas.save(p/'CHR-R19_Native_Catalogue_SameBoy_Atlas.png')
