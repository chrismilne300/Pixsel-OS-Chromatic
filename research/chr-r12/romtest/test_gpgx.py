#!/usr/bin/env python3
"""Host-only libretro fixture; fixed original SMS digest, empty BIOS/save
dirs, actual framebuffer capture. Not ModRetro FPGA or physical SMS proof."""
import argparse, ctypes as C, hashlib, json, os, struct, tempfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
p=argparse.ArgumentParser(description=__doc__);p.add_argument('core',type=Path);p.add_argument('rom',type=Path);p.add_argument('capture',type=Path);a=p.parse_args()
core=a.core.resolve();rom=a.rom.resolve();assert rom.is_file() and rom.suffix=='.sms'
assert sha(rom.read_bytes())=='04716c647235f9ef7af9c3325726a18d9e5583029b97fc6a2fe8ce9ad3f55742'
dll=C.CDLL(str(core))
class GI(C.Structure):_fields_=[('path',C.c_char_p),('data',C.c_void_p),('size',C.c_size_t),('meta',C.c_char_p)]
class SI(C.Structure):_fields_=[('name',C.c_char_p),('version',C.c_char_p),('exts',C.c_char_p),('fullpath',C.c_bool),('block_extract',C.c_bool)]
class V(C.Structure):_fields_=[('key',C.c_char_p),('value',C.c_char_p)]
ENV=C.CFUNCTYPE(C.c_bool,C.c_uint,C.c_void_p);VIDEO=C.CFUNCTYPE(None,C.c_void_p,C.c_uint,C.c_uint,C.c_size_t)
AUDIO=C.CFUNCTYPE(None,C.c_int16,C.c_int16);BATCH=C.CFUNCTYPE(C.c_size_t,C.POINTER(C.c_int16),C.c_size_t)
POLL=C.CFUNCTYPE(None);INPUT=C.CFUNCTYPE(C.c_int16,C.c_uint,C.c_uint,C.c_uint,C.c_uint)
pixel=0;frames=0;captures=[]
with tempfile.TemporaryDirectory(prefix='chr-r12-gpgx-') as td:
 d=os.fsencode(td)
 @ENV
 def env(cmd,data):
  global pixel
  if cmd in (9,31):C.cast(data,C.POINTER(C.c_char_p))[0]=d;return True
  if cmd==10:pixel=C.cast(data,C.POINTER(C.c_uint))[0];return pixel in (0,1,2)
  if cmd in (3,17):C.cast(data,C.POINTER(C.c_bool))[0]=(cmd==3);return True
  if cmd==52:C.cast(data,C.POINTER(C.c_uint))[0]=0;return True
  if cmd==15:
   v=C.cast(data,C.POINTER(V)).contents
   known={b'genesis_plus_gx_system_hw':b'auto',b'genesis_plus_gx_region_detect':b'ntsc-u',b'genesis_plus_gx_bios':b'disabled',b'genesis_plus_gx_overscan':b'disabled'}
   if v.key in known:v.value=known[v.key];return True
   return False
  return cmd in (16,37)
 @VIDEO
 def video(ptr,w,h,pitch):
  global frames
  if ptr:
   captures.append((w,h,pitch,C.string_at(ptr,pitch*h)))
   if len(captures)>2:captures.pop(0)
  frames+=1
 @AUDIO
 def audio(l,r):pass
 @BATCH
 def batch(ptr,n):return n
 @POLL
 def poll():pass
 @INPUT
 def input(p,d,i,j):return 0
 for name,typ,val in [('environment',ENV,env),('video_refresh',VIDEO,video),('audio_sample',AUDIO,audio),('audio_sample_batch',BATCH,batch),('input_poll',POLL,poll),('input_state',INPUT,input)]:
  f=getattr(dll,'retro_set_'+name);f.argtypes=[typ];f(val)
 dll.retro_init();si=SI();dll.retro_get_system_info(C.byref(si));assert b'sms' in si.exts
 gi=GI(os.fsencode(rom),None,0,None);dll.retro_load_game.argtypes=[C.POINTER(GI)];dll.retro_load_game.restype=C.c_bool
 assert dll.retro_load_game(C.byref(gi))
 for _ in range(120):dll.retro_run()
 dll.retro_unload_game();dll.retro_deinit()
 assert len(captures)==2 and captures[0]==captures[1]
 w,h,pitch,b=captures[-1];assert (w,h)==(256,192),(w,h,pitch,pixel)
 if pixel==2:
  def unpack(v):
   r=(v>>11)&31;g=(v>>5)&63;bl=v&31
   return ((r<<3)|(r>>2),(g<<2)|(g>>4),(bl<<3)|(bl>>2))
 elif pixel==0:
  def unpack(v):
   return tuple((n<<3)|(n>>2) for n in ((v>>10)&31,(v>>5)&31,v&31))
 else:
  def unpack(v):return ((v>>16)&255,(v>>8)&255,v&255)
 fmt='<I' if pixel==1 else '<H';size=struct.calcsize(fmt)
 rgb=bytes(c for y in range(h) for x in range(w) for c in unpack(struct.unpack_from(fmt,b,y*pitch+x*size)[0]))
 def sample(x,y):return tuple(rgb[(y*w+x)*3:(y*w+x)*3+3])
 def tile(x,y,h):
  if x in (0,31) or y in (0,h-1):return 0
  if y<h//3:return min(3,1+(x-1)//10)
  if y<2*h//3:return 0 if (x+y)&1 else 3
  return 3-min(2,(x-1)//10)
 palette=[sample(x*8+4,2*8+4) for x in (0,4,15,26)]
 assert max(palette[0])<=16 and palette[1][0]>=192 and max(palette[1][1:])<16 and palette[2][1]>=192 and max(palette[2][0],palette[2][2])<16 and palette[3][2]>=192 and max(palette[3][:2])<16,palette
 checked=0
 for y in range(1,23):
  for x in range(1,31):
   assert sample(x*8+4,y*8+4)==palette[tile(x,y,24)],(x,y,sample(x*8+4,y*8+4),palette)
   checked+=1
 with a.capture.open('xb') as f:f.write(f'P6\n{w} {h}\n255\n'.encode()+rgb)
 print(json.dumps({'emulator':si.name.decode(),'version':si.version.decode(),'core_sha256':sha(core.read_bytes()),'frames':frames,'resolution':[w,h],'pixel_format':pixel,'palette_rgb888':palette,'two_stable_frames':True,'matched_tile_centres':checked,'raw_rgb_sha256':sha(rgb),'rom_sha256':sha(rom.read_bytes())}))
