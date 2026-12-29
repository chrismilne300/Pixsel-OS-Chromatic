"""R50: offline exact-stock SD reader -> existing R46 gate.
This is a SameBoy peripheral model ONLY. No physical transport or ROM output.
Arguments inherited from R45: owner_capture, pinned_lib, R45 source.
"""
import collections, hashlib, sys
from pathlib import Path
from binascii import crc_hqx
from sector_gate import Observation, Rejected

def git_blob(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
src=Path(sys.argv[3]); raw=src.read_bytes()
pin='a326c17926b8596c017810314d9b15d97a2b4b15'
if raw.endswith(b'\n') and git_blob(raw)!=pin and git_blob(raw[:-1])==pin:raw=raw[:-1]
assert git_blob(raw)==pin
raw=raw.replace(b'55bec4ef41abd1f8bc6785516a1781811fe7598a1d1843b459a4aaa5f613e19d',b'b4230b22d5e35db7640678cb3af239cf65e84b74a84e1258e8de49e598878245')
scope={'__name__':'reuse_r45'}
exec(compile(raw,str(src),'exec'),scope)
globals().update({k:v for k,v in scope.items() if not k.startswith('__')})

def crc7(packet):
    c=0
    for b in packet:
        for _ in range(8):
            c<<=1
            if (b^c)&0x80:c^=9
            b=(b<<1)&255;c&=0x7f
    return (c<<1)|1

class NativeFixture:
    """Single modeled controller session; all external stores suppressed.
    Stock code is supplied by callbacks only. No stock cache wrapper executed.
    Calls direct read count=1 with persistent init/cursor/stream state.
    """
    code=((0x216,0x22e),(0x3a0,0x453),(0xd61,0x1342),(0x1401,0x143c),(0x14ba,0x1505))
    sp=0xdf00;dest=0xc400;ret=0xc200
    def __init__(self,model,source,last,kind='sdhc',fault=None,at=None):
        assert kind in ('sdhc','sdsc')
        self.source=source;self.last=last;self.kind=kind;self.fault=fault;self.at=at
        self.g=init(alloc(),model);self.pix=(C.c_uint32*(160*144))()
        setpix(self.g,self.pix);setrgb(self.g,rgb);turbo(self.g,True,True)
        self.blank=C.create_string_buffer(bytes(32768));load(self.g,self.blank,32768)
        boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50')
        self.bb=C.create_string_buffer(bytes(boot),256);bootload(self.g,self.bb,256);self.r=reg(self.g).contents
        self.steps=0;self.commands=[];self.records=[];self.blocked=collections.Counter();self.errors=[]
        self.closed=False;self.active=None;self.next_lba=None;self.stream=collections.deque();self.ocr=[]
        self.s203=0xff;self.s213=0x7f;self.phase='init';self.copied=[];self.produced=None;self.request=None
        try:
            for _ in range(20):
                if self.r.pc==0x100:break
                run(self.g)
            assert self.r.pc==0x100
            for i in range(4):write(self.g,0xc125+i,255)
            write(self.g,0xc129,0x5a)
            self.callbacks=(RT(self.rd),WT(self.wr));rdset(self.g,self.callbacks[0]);wrset(self.g,self.callbacks[1])
            self.invoke(0x216);assert self.s213==2
            assert self.invoke(0x1017)==0
            assert (self.s203,self.cursor(),read(self.g,0xc129))==(3 if kind=='sdhc' else 2,1,1)
            self.init_steps=self.steps; self.phase='read'
        except BaseException:
            self.close();raise
    def close(self):
        if self.g:free(self.g);dealloc(self.g);self.g=None
        self.closed=True
    def mem(self,a,n):return bytes(read(self.g,a+i) for i in range(n))
    def cursor(self):return int.from_bytes(self.mem(0xc125,4),'little')
    def allowed(self,a):return any(lo<=a<hi for lo,hi in self.code)
    def response(self):
        cmd=self.active['command']
        if cmd in (0x40,0x48,0x77):return 1
        if cmd in (0x69,0x7a,0x4c):return 0
        if cmd==0x52:return 1 if self.fault=='status' and self.request==self.at else 0
        self.errors.append(('command',cmd));return 255
    def rd(self,g,a,v):
        try:
            if a==0x203:return self.s203
            if a==0x213:return self.s213
            if self.allowed(a):return rom[a]
            if a==0xbf00:return 0x40
            if a==0xbe00:
                if self.active is not None:
                    return self.response() if len(self.active['tx'])>=9 else 255
                if self.ocr:return self.ocr.pop(0)
                if not self.stream and self.next_lba is not None and self.phase=='read':
                    lba=self.next_lba
                    if self.fault=='token' and self.request==self.at:return 255
                    assert lba==self.request and 0<=lba<=self.last and self.produced is None
                    b=self.source(lba);assert type(b) is bytes and len(b)==512
                    crc=crc_hqx(b,0).to_bytes(2,'big')
                    if self.request==self.at:
                        if self.fault=='crc':crc=bytes([crc[0],crc[1]^1])
                        if self.fault=='data':b=bytes([b[0]^1])+b[1:]
                    self.produced=(lba,crc)
                    self.stream.extend(b'\xff\xfe'+b+crc);self.next_lba+=1
                return self.stream.popleft() if self.stream else 255
            if a<0x8000 or 0xa000<=a<0xc000:self.errors.append(('read',a,self.r.pc));return 0
            return v
        except Exception as e:self.errors.append(('read_exception',str(e)));return 255
    def wr(self,g,a,v):
        if 0xc000<=a<0xe000:
            if self.phase=='read' and self.dest<=a<self.dest+512:self.copied.append((a,v))
            elif not (0xc125<=a<=0xc129 or self.sp-128<=a<=self.sp+10):self.errors.append(('wram',a,self.r.pc))
            return True
        self.blocked[a]+=1
        if a==0x213:self.s213=v
        elif a==0x203:self.s203=v
        elif a==0xbe00:
            if self.active is not None:self.active['tx'].append(v)
        elif a not in (0xbf00,0xbf80):self.errors.append(('store',a,self.r.pc))
        return False
    def finish_command(self):
        c=self.active;cmd,arg=c['command'],c['arg']
        head=bytes([cmd])+arg.to_bytes(4,'big')
        packet=bytes(c['tx'])
        assert packet[:9]==b'\xff'+head+bytes([crc7(head) if c['entry']==0x0dbb else 255])+b'\xff\xff'
        assert set(packet[9:])<={255}
        status=self.r.de&255
        self.commands.append({'command':cmd,'arg':arg,'status':status})
        if cmd==0x7a:self.ocr[:]=[0x40 if self.kind=='sdhc' else 0,0,0,0]
        if cmd==0x4c:self.stream.clear();self.next_lba=None
        if cmd==0x52 and status==0:
            scale=1 if self.kind=='sdhc' else 512
            assert arg%scale==0 and arg//scale==self.request
            self.stream.clear();self.next_lba=arg//scale
        self.active=None
    def invoke(self,pc,args=()):
        for i,w in enumerate((self.ret,*args)):
            write(self.g,self.sp+2*i,w&255);write(self.g,self.sp+2*i+1,w>>8)
        self.r.sp=self.sp;self.r.pc=pc
        self.r.af=self.r.bc=self.r.de=self.r.hl=0
        for _ in range(650000):
            assert not self.errors,self.errors[:4]
            if self.active is not None and self.r.pc==self.active['ret']:self.finish_command()
            if self.r.pc==self.ret:
                assert self.r.sp==self.sp+2 and self.active is None
                return self.r.de&255
            if self.r.pc in (0x0dbb,0xf54):
                assert self.active is None
                self.active=dict(command=read(self.g,self.r.sp+2),arg=int.from_bytes(self.mem(self.r.sp+3,4),'little'),ret=int.from_bytes(self.mem(self.r.sp,2),'little'),entry=self.r.pc,tx=[])
            assert self.allowed(self.r.pc),hex(self.r.pc)
            run(self.g);self.steps+=1
            assert self.steps<=20_000_000
        raise Rejected('outer CPU budget')
    def observe(self,lba):
        if self.closed:raise Rejected('terminal native fixture')
        try:
            assert 0<=lba<=self.last and len(self.records)<4096
            self.request=lba;self.produced=None
            # Fill destination + guards with an inert value using emulator setup only.
            self.phase='host'
            rdset(self.g,RT());wrset(self.g,WT())
            for i in range(-1,513):write(self.g,self.dest+i,0x5a)
            rdset(self.g,self.callbacks[0]);wrset(self.g,self.callbacks[1])
            self.phase='read';self.copied=[]
            before=len(self.commands);status=self.invoke(0x1283,(lba&65535,lba>>16,self.dest,1))
            data=self.mem(self.dest,512);cursor=self.cursor()
            assert self.mem(self.dest-1,1)==self.mem(self.dest+512,1)==b'\x5a'
            wire=None
            if status==0:
                assert self.copied==[(self.dest+i,v) for i,v in enumerate(data)]
                assert self.produced is not None and self.produced[0]==lba
                wire=self.produced[1] # generated by peripheral fixture, never from hardware
                assert len(self.stream)==1 and self.stream[0]==wire[1]
            self.records.append({'lba':lba,'status':status,'cursor':cursor,'bytes_copied':len(self.copied),'command_count':len(self.commands)-before})
            if status!=0:self.closed=True
            return Observation(lba,status,cursor,data,wire)
        except BaseException:
            self.closed=True;raise
