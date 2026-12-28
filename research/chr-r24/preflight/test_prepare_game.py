from pathlib import Path
import sys,json,io
from PIL import Image
from prepare_game import *
rom=Path(sys.argv[1]).read_bytes();art=Path(sys.argv[2]).read_bytes()
src=Path(sys.argv[1]).name
base=dict(rom=rom,source_filename=src,proposed_path="GBC/"+src,title="Mý Little Pocket Milo",image_bytes=art)
a=prepare_game(**base);b=prepare_game(**base)
assert a.receipt()==b.receipt() and a.cover==b.cover
assert a.rom is rom and a.native_title=="MY LITTLE POCKET MILO" and len(a.cover)==1288
renamed=a.edit_title("Milo - bedtime")
assert renamed.rom is a.rom and renamed.cover is a.cover and renamed.proposed_path==a.proposed_path and renamed.source_filename==a.source_filename
other=prepare_game(**(base|{"proposed_path":"ROM Hacks/"+src}))
assert digest(other.rom)==digest(a.rom) and other.proposed_path!=a.proposed_path
no_art=prepare_game(**(base|{"image_bytes":None}));assert no_art.cover is None and no_art.rom is rom
foreign=prepare_game(**(base|{"title":"猫のゲーム","native_override":"CAT GAME"}))
assert foreign.title=="猫のゲーム" and foreign.native_title=="CAT GAME"
assert all(not x.receipt()["device_binding"] and x.receipt()["actual_sfn"] is None for x in (a,renamed,other,no_art,foreign))
bad=[("traversal",{"proposed_path":"GBC/../"+src}),("absolute",{"proposed_path":"/GBC/"+src}),("save_folder",{"proposed_path":"EDGB/"+src}),("reserved",{"proposed_path":"GBC/CON.gbc"}),("bad_extension",{"proposed_path":"GBC/game.srm"}),("changed_extension",{"proposed_path":"GBC/game.gb"}),("source_traversal",{"source_filename":"../"+src}),("control_title",{"title":"x\nY"}),("empty_title",{"title":""}),("long_native",{"title":"A"*33}),("unsupported_native",{"title":"猫"}),("bad_image",{"image_bytes":b"not an image"}),("short_rom",{"rom":b"abc"})]
gif=io.BytesIO();Image.new("RGB",(2,2),"red").save(gif,format="GIF",save_all=True,append_images=[Image.new("RGB",(2,2),"green")],duration=10)
bad.append(("animated_cover",{"image_bytes":gif.getvalue()}))
rejected=[]
for name,patch in bad:
    try:prepare_game(**(base|patch))
    except (ValueError,OSError):rejected.append(name)
    else:raise AssertionError(name)
print(json.dumps({"source_rom_sha256":digest(rom),"source_art_sha256":digest(art),"prepared":a.receipt(),"renamed":renamed.receipt(),"other_directory":other.receipt(),"no_art":no_art.receipt(),"unicode_title":foreign.receipt(),"deterministic":True,"rom_unchanged":True,"negative_cases_rejected":rejected,"network_access":False,"physical_writes":0},indent=2,ensure_ascii=False))
