/* Host-only smoke test. External JSNES v1.2.1 exact source pin verified
 * separately; no browser, network, file mapper or physical device. */
const fs=require('fs'), path=require('path'), crypto=require('crypto'), assert=require('assert');
const [src,romFile,outFile]=process.argv.slice(2);
assert(src && romFile && outFile);
const {NES}=require(path.resolve(src,'src/index.js'));
const rom=fs.readFileSync(romFile);
assert.strictEqual(rom.length,24592);
assert.strictEqual(crypto.createHash('sha256').update(rom).digest('hex'),'75a40bbf1a3c1ca76537920f22379f1532e0752a79e38622a84d1463f15d3ad8');
let frames=0,last,prev;
const nes=new NES({onFrame(pixels){prev=last;last=pixels.slice();frames++;},emulateSound:false});
nes.loadROM(rom.toString('latin1'));
for(let i=0;i<120;i++)nes.frame();
assert(last && prev && last.length===256*240);
assert.strictEqual(nes.rom.mapperType,0);
assert(last.every((p,i)=>p===prev[i]),'static raster instability');
const palette=[0,0x0019bc,0x03f42b,0xdc0e22]; // exact JSNES NTSC palette entries $0f,$16,$2a,$12 (BGR-packed integers)
function tile(x,y,h){if(x===0||x===31||y===0||y===h-1)return 0;if(y<Math.floor(h/3))return Math.min(3,1+Math.floor((x-1)/10));if(y<Math.floor(2*h/3))return (x+y)&1?0:3;return 3-Math.min(2,Math.floor((x-1)/10));}
let checked=0, errors=0, examples=[];
for(let y=1;y<29;y++)for(let x=1;x<31;x++){let got=last[(y*8+4)*256+x*8+4],want=palette[tile(x,y,30)];if(got!==want){errors++;if(examples.length<6)examples.push([x,y,got.toString(16),want.toString(16)]);}checked++;}
if(errors) console.log('Pixel mismatches',errors,examples);
assert.strictEqual(errors,0);
let pix=Buffer.alloc(256*240*3);
last.forEach((v,i)=>{pix[i*3]=v&255; pix[i*3+1]=(v>>8)&255;pix[i*3+2]=(v>>16)&255;});
fs.writeFileSync(outFile,Buffer.concat([Buffer.from('P6\n256 240\n255\n'),pix]),{flag:'wx'});
console.log(JSON.stringify({emulator:'JSNES v1.2.1',frames,dimensions:[256,240],mapper:nes.rom.mapperType,stable_two_frames:true,matched_tile_centers:checked,raw_rgb_sha256:crypto.createHash('sha256').update(pix).digest('hex')}));
