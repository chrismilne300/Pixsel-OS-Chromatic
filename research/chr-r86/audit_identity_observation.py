#!/usr/bin/env python3
"""Offline observation audit: pinned source and actual UI routines, fake LVGL.
No serial transport, hardware, firmware build, device commands or programmer.
"""
import hashlib,json,re,subprocess,sys,tempfile
from pathlib import Path
mcu,stock,candidate,receipt=map(Path,sys.argv[1:5])
expected={
 'components/osd/status/fw.c':'baf0664bf7b7e75da526cd2b8a8dc443b132f3a0',
 'components/osd/system/serial_num.c':'4eb9c0a08baa62767c3d1537e733ac11d603233e',
 'main/fpga_rx.c':'429026fc2dd709b00ade2a3d61128fe4709b753a',
 'CHANGELOG.md':'f68873a8ace77bb276431c8c1ff5b8711342804c'}
def gitblob(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
for p,h in expected.items():assert gitblob(mcu/p)==h,p
assert gitblob(stock)=='3a4dd41a200936095a87cae98665438868d4e175'
candidate_hash=hashlib.sha256(candidate.read_bytes()).hexdigest()
assert candidate_hash==json.loads(receipt.read_text())['source_sha256']['system_monitor.sv']
assert candidate_hash=='85fdb47dba5a9f8e5f8ae606ca6de3d4da0ae8e2e8a3c0ac132f6858718e597d'
s,c=stock.read_text(),candidate.read_text()
fw=(mcu/'components/osd/status/fw.c').read_text()
sn=(mcu/'components/osd/system/serial_num.c').read_text()
rx=(mcu/'main/fpga_rx.c').read_text()
change=(mcu/'CHANGELOG.md').read_text()
assert 'PCB-aware battery voltage estimate' in change
assert 'wire pcb_version = !VERSION_DET;' in s and 'wire pcb_version = !VERSION_DET;' in c
for v in [s,c]:
 assert v.count('{pcb_version, 1\'d0, volt[13:8]}')>=2
 assert 'wire pcb_version = !VERSION_DET;' in v
# Exact stock application version constant and candidate source identity.
def rtlnum(v,key):
 return int(re.search(r'\b'+key+r"\s*=\s*\d+'d(\d+);",v)[1])
assert re.search(r"reg \[13:0\] version\s*=\s*\{\s*1'd0,.*?1'd0,.*?6'd14,.*?6'd18\s*//[^\n]*\n\s*\};",s,re.S)
assert [rtlnum(c,k) for k in ['MAJOR','MINOR','DEBUG']]==[0,8,1]
for kind,following in [('VoltageAA','VoltageLiPo'),('VoltageLiPo','')]:
 start=rx.index('case kRxCmd_'+kind+':')
 body=rx[start:rx.index('break;',start)]
 assert 'uint8_t pcb_version = (rxdata >> 15);' in body
 assert re.search(r'if \(pcb_version == 1\)\s*\{\s*// rev 100-0843-02',body)
 assert re.search(r'else if \(pcb_version == 0\)\s*\{\s*// rev 100-0171_06',body)
 assert 'Battery_UpdateVoltage(result,' in body
# UI serial number is an MCU provisioned string, not direct FPGA die marking.
assert 'esp_efuse_read_field_blob(pEFuses, _Ctx.SerialNumStr,' in sn
assert 'lv_label_set_text(_Ctx.pSerialNumObj, (const char*)_Ctx.SerialNumStr)' in sn
# Check that the displayed version is cached on creation, not updated in setter.
def function(txt,prefix):
 start=txt.index(prefix);o=txt.index('{',start);depth=0
 for j,ch in enumerate(txt[o:],o):
  depth+=(ch=='{')-(ch=='}')
  if depth==0:return txt[start:j+1]
 raise AssertionError(prefix)
draw=function(fw,'OSD_Result_t Firmware_Draw(void* arg)')
transition=function(fw,'OSD_Result_t Firmware_OnTransition(void* arg)')
setter=function(fw,'void Firmware_SetFPGAVersion(uint8_t VersionMajor')
assert 'if (_Ctx.pFPGAInfo == NULL)' in draw
assert 'pFPGAInfo' not in setter
assert 'pFPGAInfo' in transition
rxstart=rx.index('case kRxCmd_FWVer:')
rxend=rx.index('case kRxCmd_StatusExtended:',rxstart)
branch=rx[rxstart:rxend]
assert 'Firmware_SetFPGAVersion(fpga_version_major, fpga_version_minor, fpga_debug);' in branch
types=fw[fw.index('enum {'):fw.index('static const char* TAG')]
# The C executable contains only local version observation and UI routines
# with memory-only fake widget operations. No firmware runtime is linked.
stub=r'''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <assert.h>
typedef struct {int x,y;} lv_point_t;
typedef struct widget { bool valid; struct widget* parent; char text[64]; } lv_obj_t;
static lv_obj_t widgets[128];static size_t count;
typedef int OSD_Result_t;
enum { kOSD_Result_Ok, kOSD_Result_Err_NullDataPtr };
enum { LV_ALIGN_TOP_LEFT, LV_ALIGN_BOTTOM_RIGHT, LV_PART_MAIN, kRxCmd_FWVer };
#define ARRAY_SIZE(x) (sizeof(x)/sizeof((x)[0]))
#define lv_snprintf snprintf
static int img_chromatic;
static lv_obj_t* create(lv_obj_t* p){assert(count<128);lv_obj_t* w=&widgets[count++];w->valid=true;w->parent=p;return w;}
#define lv_label_create create
#define lv_obj_create create
#define lv_img_create create
static void lv_label_set_text(lv_obj_t* w,const char* text){assert(w->valid);snprintf(w->text,sizeof(w->text),"%s",text);}
#define lv_obj_align(...) ((void)0)
#define lv_obj_add_style(...) ((void)0)
#define lv_obj_remove_style_all(...) ((void)0)
#define lv_obj_set_size(...) ((void)0)
#define lv_img_set_src(...) ((void)0)
static bool lv_obj_is_valid(lv_obj_t* w){return w&&w->valid;}
static void lv_obj_del(lv_obj_t* w){assert(w->valid);for(size_t i=0;i<count;i++){if(widgets[i].valid&&widgets[i].parent==w)lv_obj_del(&widgets[i]);}w->valid=false;}
'''
test=r'''
int main(void){
 unsigned cases=0;
 for(unsigned raw=0;raw<65536;raw++){
  decode((uint16_t)raw);
  assert(_Ctx.FPGAVersionMajor==(raw%64));
  assert(_Ctx.FPGAVersionMinor==((raw/64)%64));
  assert(_Ctx.FPGA_IsDebugBuild==((raw/4096)%2));
  cases++;
 }
 lv_obj_t* screen=create(NULL);
 _Ctx.ShowDetails=true;
 decode(STOCK_WORD);
 assert(Firmware_Draw(screen)==kOSD_Result_Ok);
 assert(strcmp(_Ctx.pFPGAInfo->text,"v18.14 ")==0);
 printf("initial=%s\n",_Ctx.pFPGAInfo->text);
 decode(CANDIDATE_WORD);
 assert(_Ctx.FPGAVersionMajor==0&&_Ctx.FPGAVersionMinor==8&&_Ctx.FPGA_IsDebugBuild);
 assert(Firmware_Draw(screen)==kOSD_Result_Ok);
 assert(strcmp(_Ctx.pFPGAInfo->text,"v18.14 ")==0);
 printf("same_view_after_change=%s\n",_Ctx.pFPGAInfo->text);
 assert(Firmware_OnTransition(NULL)==kOSD_Result_Ok);
 assert(Firmware_Draw(screen)==kOSD_Result_Ok);
 assert(strcmp(_Ctx.pFPGAInfo->text,"v0.8 (dbg)")==0);
 printf("recreated_view=%s\n",_Ctx.pFPGAInfo->text);
 decode(STOCK_WORD);
 assert(Firmware_Draw(screen)==kOSD_Result_Ok);
 assert(strcmp(_Ctx.pFPGAInfo->text,"v0.8 (dbg)")==0);
 printf("same_view_after_restore=%s\n",_Ctx.pFPGAInfo->text);
 assert(Firmware_OnTransition(NULL)==kOSD_Result_Ok);
 assert(Firmware_Draw(screen)==kOSD_Result_Ok);
 assert(strcmp(_Ctx.pFPGAInfo->text,"v18.14 ")==0);
 printf("recreated_view_after_restore=%s\n",_Ctx.pFPGAInfo->text);
 printf("decoded_cases=%u\n",cases);return 0;
}
'''
# Derive the mock values from the verified RTL constants; they are not
# sent to any interface. The mock only handles local C calls.
defines='#define STOCK_WORD (18+(14<<6))\n#define CANDIDATE_WORD (0+(8<<6)+(1<<12))\n'
with tempfile.TemporaryDirectory(prefix='identity-observation-') as temp:
 p=Path(temp)/'audit.c';exe=Path(temp)/'audit'
 p.write_text(stub+types+draw+'\n'+transition+'\n'+setter+'\nvoid decode(uint16_t rxdata){switch(kRxCmd_FWVer){'+branch+'}}\n'+defines+test)
 subprocess.run(['gcc','-std=c11','-Werror',str(p),'-o',str(exe)],check=True,capture_output=True)
 output=subprocess.run([str(exe)],check=True,capture_output=True,text=True,timeout=10).stdout
result=dict(line.split('=',1) for line in output.splitlines())
assert result['decoded_cases']=='65536'
print(json.dumps({
 'mcu_commit':'63ed3b62b16768ad2415c9e3b865b438ca40fcc6','pinned_mcu_blobs':expected,
 'pinned_stock_monitor_blob':gitblob(stock),'candidate_monitor_sha256':candidate_hash,
 'pcb_revisions':{'stock_version_detect_1':'100-0171_06 original','stock_version_detect_0':'100-0843-02 revised'},
 'pcb_flag_used_for':'MCU AA/LiPo battery-voltage calibration, not die identity',
 'serial_scope':'MCU provisioned device serial string; no demonstrated mapping to die revision',
 'stock_firmware_identity':'18.14','candidate_source_firmware_identity':'0.8 (dbg)',
 'mock_c_results':result,
 'scope':'Pinned public MCU v4.6 source, stock and candidate RTL constants and actual selected native C routines using fake memory-only UI; owner MCU version not verified; no physical observation, no real transport or programmer, no new firmware'
},indent=2))
