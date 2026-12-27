#!/usr/bin/env python3
"""Execute the pinned *unchanged* Android Java sender method + checksum on
host-side in-memory RGBA bitmap stand-ins. No Android runtime, BLE, device I/O.
Network fetch, if used, is strictly public source download; no hardware access.
"""
import argparse
import hashlib
import pathlib
import subprocess
import urllib.request

COMMIT = "f2fadabee9b05df1f62c9c97354813d1f8de943a"
BASE = "app/src/main/java/com/adafruit/bluefruit/le/connect/"
FILES = {
    "ImageTransferFragment.java": (BASE+"app/imagetransfer/ImageTransferFragment.java","3debe152db2f5e62fe01b56f40c3e8f9e229ab96"),
    "BlePeripheralUart.java": (BASE+"ble/central/BlePeripheralUart.java","c51a88916dc8b4eed40326173527a09812dbb859"),
    "ImageTransferFormatSelectorPageFragment.java": (BASE+"app/imagetransfer/ImageTransferFormatSelectorPageFragment.java","058c1ec86ea92341ce80d3973d59ac10d4d2b1f5"),
}
V4_COMMIT = "1ad31a97f90315da7403585d9ad64f6e9c1ca3fa"
V4_BASE = BASE+"v4/"
V4_FILES = {
    "ImageTransferFragment.java": (V4_BASE+"app/imagetransfer/ImageTransferFragment.java","e4cfccd1210db8a32f6d8d80d6999ac79a99a716"),
    "BlePeripheralUart.java": (V4_BASE+"ble/central/BlePeripheralUart.java","eba5245377e446e1a3d930c3a2801b5cb06f9bcc"),
    "ImageTransferFormatSelectorPageFragment.java": (V4_BASE+"app/imagetransfer/ImageTransferFormatSelectorPageFragment.java","7c89d35af206afa07c09ca7056f17ee006feac60"),
}
PALETTE = [0xff0000,0x00ff00,0x0000ff,0xffffff,0x000000,0xffff00,0x00ffff,0xff8000,
           0x804000,0x808080,0x004080,0x80ff80,0x202020,0x404040,0x8080ff,0xffe0a0]

def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()

def get_source(name, upstream, version):
    if version == "4":
        files, repo, commit = V4_FILES, "Bluefruit_LE_Connect_Android_V4", V4_COMMIT
    else:
        files, repo, commit = FILES, "Bluefruit_LE_Connect_Android_v2", COMMIT
    path, sha = files[name]
    if upstream:
        data = (upstream / name).read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/adafruit/{repo}/{commit}/{path}"
        with urllib.request.urlopen(url,timeout=40) as response:
            data = response.read(1024*1024)
    if git_blob(data) != sha:
        raise ValueError(f"source blob mismatch: {name}")
    print(f"SOURCE_BLOB {sha} {name}",flush=True)
    return data.decode("utf-8")

def extract(src, first, last, start):
    lines = src.splitlines(keepends=True)
    result = "".join(lines[first-1:last])
    if not result.strip().startswith(start) or not result.strip().endswith("}"):
        raise ValueError("source gate extracted unexpected method bounds")
    return result

# Minimal fake classes only for host RGBA input. All byte conversion, framing,
# and one-byte checksum operations below are supplied by pinned upstream extraction.
WRAPPER = r'''
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.Path;
class SenderFixture {
    static final int[] palette={0xff0000,0x00ff00,0x0000ff,0xffffff,0x000000,0xffff00,0x00ffff,0xff8000,
      0x804000,0x808080,0x004080,0x80ff80,0x202020,0x404040,0x8080ff,0xffe0a0};
    static final class Bitmap {
        enum Config { ARGB_8888 }
        final int width,height; final byte[] rgba;
        Bitmap(int w,int h,byte[] pixels){width=w;height=h;rgba=pixels;}
        int getWidth(){return width;}
        int getHeight(){return height;}
        int getRowBytes(){return width*4;}
        static Bitmap createBitmap(int w,int h,Config cfg){return new Bitmap(w,h,new byte[w*h*4]);}
        void copyPixelsToBuffer(ByteBuffer buffer){buffer.put(rgba);}
        void recycle(){}
    }
    static final class Canvas {
        final Bitmap dest;
        Canvas(Bitmap b){dest=b;}
        void drawBitmap(Bitmap src,int x,int y,Paint p){System.arraycopy(src.rgba,0,dest.rgba,0,src.rgba.length);}
    }
    static final class Paint {}
    static final class BitmapDrawable {
        final Bitmap bitmap;
        BitmapDrawable(Bitmap b){bitmap=b;}
        Bitmap getBitmap(){return bitmap;}
    }
    static final class ImageView {
        final BitmapDrawable drawable;
        ImageView(Bitmap b){drawable=new BitmapDrawable(b);}
        BitmapDrawable getDrawable(){return drawable;}
    }
    ImageView mCameraImageView;
    byte[] frame;
    void sendCrcData(byte[] data,int n){frame=appendCrc(data);}
    void generate(Path path,int side,boolean magenta) throws Exception {
        byte[] rgba=new byte[side*side*4];
        int k=0;
        for(int y=0;y<side;y++)for(int x=0;x<side;x++){
            int rgb=palette[(y*4/side)*4+x*4/side];
            if(magenta && x==0 && y==0) rgb=0xff00ff;
            rgba[k++]=(byte)(rgb>>>16); rgba[k++]=(byte)(rgb>>>8); rgba[k++]=(byte)rgb; rgba[k++]=(byte)0xff;
        }
        mCameraImageView=new ImageView(new Bitmap(side,side,rgba));
        sendImage(0,false); // acknowledged transfer mode, 16-bit; no real GATT
        if(frame==null) throw new IllegalStateException("missing frame");
        Files.write(path,frame);
    }
    public static void main(String[] args)throws Exception{
        SenderFixture s=new SenderFixture();
        Path p=Path.of(args[0]);
        s.generate(p.resolve("palette4.bin"),4,false);
        s.generate(p.resolve("magenta4.bin"),4,true);
        s.generate(p.resolve("palette32.bin"),32,false);
    }
'''
def independent_expected(side,magenta):
    # Independent mathematical oracle, not a substitute for actual Java execution.
    prefix=b"!I"+bytes([16])+side.to_bytes(2,"little")*2
    p=bytearray(prefix)
    for y in range(side):
        for x in range(side):
            v=0xff00ff if magenta and x==y==0 else PALETTE[(y*4//side)*4+x*4//side]
            r,g,b=(v>>16)&255,(v>>8)&255,v&255
            p.extend(((r//8)*2048+(g//4)*32+(b//8)).to_bytes(2,"little"))
    p.append(255-sum(p)%256)
    return bytes(p)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--work-dir",type=pathlib.Path,required=True)
    ap.add_argument("--app-version",choices=("3","4"),default="3",help="pinned legacy 3.5.0 or V4 4.0.0 source")
    ap.add_argument("--upstream-dir",type=pathlib.Path,help="local source copies; all verified against pinned Git blobs")
    args=ap.parse_args()
    w=args.work_dir.resolve()
    w.mkdir(parents=True,exist_ok=True)
    print(f"APP_SOURCE_VERSION {args.app_version}",flush=True)
    frag=get_source("ImageTransferFragment.java",args.upstream_dir,args.app_version)
    uart=get_source("BlePeripheralUart.java",args.upstream_dir,args.app_version)
    presets=get_source("ImageTransferFormatSelectorPageFragment.java",args.upstream_dir,args.app_version)
    assert "new Size(4, 4)," in presets and "new Size(32, 32)," in presets
    send=extract(frag,774 if args.app_version=="4" else 777,856 if args.app_version=="4" else 859,"private void sendImage(")
    crc=extract(uart,308,322,"public static byte[] appendCrc(")
    java=w/"SenderFixture.java"
    java.write_text(WRAPPER+send+crc+"\n}\n",encoding="utf-8")
    subprocess.run(["java",str(java),str(w)],check=True)
    for name,side,magenta in (("palette4.bin",4,False),("magenta4.bin",4,True),("palette32.bin",32,False)):
        packet=(w/name).read_bytes()
        if packet!=independent_expected(side,magenta):
            raise ValueError(f"actual upstream Java packet differs from independent byte oracle: {name}")
        print(f"ACTUAL_PINNED_JAVA {name} {len(packet)} bytes sha256 {hashlib.sha256(packet).hexdigest()}")
        print(f"PIXELS {name} {hashlib.sha256(packet[7:-1]).hexdigest()}")
        if side==4:
            print(f"HEX {name} {packet.hex()}")
    print("PASS exact pinned Android sendImage + appendCrc; host synthetic RGBA stand-ins only")
if __name__=="__main__":
    main()
