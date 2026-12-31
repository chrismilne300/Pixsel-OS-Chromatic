#!/usr/bin/env python3
"""Execute exact pinned clock/transfer C++ methods with fake USB only.
No libusb linkage, no device paths, no real programmer, no firmware input.
"""
import hashlib, json, re, subprocess, sys, tempfile, zipfile
from pathlib import Path
loader,receipt,inventory,owner=map(Path,sys.argv[1:5])
provenance=json.loads(receipt.read_text())
assert provenance['loader']['commit']=='befbab4f646207dbaf1daf8b144dd980ad283dd5'
def check_blob(n):
    raw=(loader/n).read_bytes()
    expected=next(x['blob_sha'] for x in provenance['verified_git_blobs'] if x['path']=='src/'+n)
    assert hashlib.sha1(b'blob %d\x00'%len(raw)+raw).hexdigest()==expected
    return raw.decode(),expected
bridge,bsha=check_blob('gwu2x_jtag.cpp')
gowin,gsha=check_blob('gowin.cpp')
def method(s,signature):
    i=s.index(signature); start=s.index('{',i); depth=0
    for j in range(start,len(s)):
        if s[j]=='{':depth+=1
        if s[j]=='}':
            depth-=1
            if depth==0:return s[i:j+1]
    raise AssertionError(signature)
xfer=method(bridge,'bool GowinGWU2x::xfer(')
clk=method(bridge,'int GowinGWU2x::setClkFreq(')
# Existing SRAM path makes no request to shift the configured clock.
for name in ['void Gowin::programSRAM(', 'bool Gowin::writeSRAM(', 'bool Gowin::eraseSRAM(', 'void Gowin::reset(', 'Gowin::send_command(']:
    assert 'setClkFreq' not in method(gowin,name)
with zipfile.ZipFile(inventory) as z:
    h=z.read('programmer-help.stdout.txt').decode('utf-8-sig')
    line=re.search(r'--frequency <string>, --freq <string>\s+default is 2\.5MHz\. More options:\s+([^\r\n]+)',h)
    assert line and '15MHz;' in line.group(1)
    options=line.group(1).strip()
    assert re.search(r'0: Gowin USB Cable\(GWU2X\);',h)
    for op in ['2: SRAM Program;','3: SRAM Read;','4: SRAM Program and Verify;']:assert op in h
with zipfile.ZipFile(owner) as z:
    scan=z.read('01-scan-stdout.txt').decode('utf-8-sig')
    codes=z.read('02-pre-codes-stdout.txt').decode('utf-8-sig')
    o=json.loads(z.read('CHR-R80A-report.json').decode('utf-8-sig'))
    for s in [scan,codes]:assert 'Gowin USB Cable(GWU2X)/0/None/null@1.33 MHz' in s
    for t in ['0x0001281B','0x1337D00D','0x70026020']:assert t in codes
    # The actual owner receipt already verified scan/read-only state; prevent
    # the audit from accidentally treating an executed load as the preflight.
    assert o['status']=='HOLD_BEFORE_STOCK_LOAD' and o['phase']=='preflight' and o['stock_attempt_reserved'] is False
    assert set(o['stages'])=={'01-scan','02-pre-codes'}
# The following class has ONLY a fake interface. No USB headers or libraries.
harness=r'''
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <stdexcept>
#include <vector>
#include <cassert>
enum libusb_error { fake_error=-7 };
const char* libusb_strerror(libusb_error){return "fake";}
static constexpr int EP_OUT=1, EP_IN=2;
static constexpr int GWU2X_SET_FREQ_FAST=0xAB;
static int scenario, out_len, calls, in_calls, status_calls;
static std::vector<int> bytes;
void printInfo(const std::string&){}
void printError(const std::string&){}
void printSuccess(const std::string&,bool){}
int libusb_bulk_transfer(void*, int ep,uint8_t* p,int len,int* actual,int){
    ++calls;
    if(calls>16) throw std::runtime_error("fake bounded step limit");
    if(ep==EP_OUT){
        bytes.assign(p,p+len);out_len=len;
        if(scenario==3){*actual=0;return -7;}
        *actual=scenario==1?1:scenario==2?0:len;return 0;
    }
    if(ep==0x83){++status_calls;*actual=scenario==4?0:len;return scenario==4?-7:0;}
    if(ep==EP_IN){++in_calls;*actual=scenario==5?0:len;
        if(*actual)memset(p,0xA5,*actual);return 0;}
    throw std::runtime_error("unexpected fake endpoint");
}
struct GowinGWU2x {
    uint8_t _xfer_buf[16]={};
    uint32_t _xfer_pos=0;
    uint32_t _clkHZ=0;
    bool _verbose=false;
    void* _dev=nullptr;
    void displayCmd(){}
    bool xfer(uint8_t*,uint16_t,const uint16_t timeout=1000);
    int setClkFreq(uint32_t);
};
'''
runner=r'''
int main(){
    const uint32_t reqs[]={119999,120000,234375,234376,239999,240000,1330000,2500000,6000000,10000000,14999999,15000000,15000001,20000000,30000000,30000001};
    for(auto req:reqs){
        GowinGWU2x g; scenario=0;calls=0;bytes.clear();
        int ret=g.setClkFreq(req);
        const bool allowed=req>=120000 && req<=30000000;
        assert((ret>=0)==allowed);
        if(allowed){assert(calls==1 && bytes.size()==2 && ret==int(60000000u/(60000000u/req)));}
        else assert(calls==0);
        // Only report nominal frequency; no interpretation of protocol bytes
        // as physical clock unless measured.
        printf("freq,%u,%d,%d\n",req,ret,calls);
    }
    for(int k=0;k<4;k++){
        GowinGWU2x g;scenario=k;calls=0;
        int ret=g.setClkFreq(15000000);
        assert(ret==(k==3?-1:15000000));
        printf("clockfault,%d,%d,%u,%d\n",k,ret,g._clkHZ,calls);
    }
    for(int k=0;k<6;k++){
        GowinGWU2x g;scenario=k;calls=0;in_calls=0;status_calls=0;
        g._xfer_pos=2;uint8_t rx[2]={};
        int result=-99;
        try{result=g.xfer(rx,2)?1:0;}
        catch(const std::runtime_error&){result=-2;}
        int expected=k==3?0:k==5?-2:1;
        assert(result==expected);
        printf("readfault,%d,%d,%d,%d,%d\n",k,result,calls,status_calls,in_calls);
    }
}
'''
def execute_fake(xfer,clk):
  with tempfile.TemporaryDirectory(prefix='chr-r84-fake-') as tmp:
    p=Path(tmp)
    # exact extracted methods, only compiler-visible fake API
    (p/'audit.cpp').write_text(harness+xfer+'\n'+clk+'\n'+runner)
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra',str(p/'audit.cpp'),'-o',str(p/'audit')],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    # no USB library; fake test program only
    return subprocess.run([str(p/'audit')],check=True,capture_output=True,text=True,timeout=5).stdout
out=execute_fake(xfer,clk)
latest=None
if len(sys.argv)>5:
    upstream=Path(sys.argv[5])
    files={}
    for n,expected in [('gwu2x_jtag.cpp','cb2a55f3c9daedda4d7cf18921941691fecb9438'),('gowin.cpp','d0e42e50029f692ca0a6aa67b839b5c34a29c152')]:
        data=(upstream/n).read_bytes()
        assert hashlib.sha1(b'blob %d\x00'%len(data)+data).hexdigest()==expected
        files[n]=data.decode()
    x2=method(files['gwu2x_jtag.cpp'],'bool GowinGWU2x::xfer(')
    c2=method(files['gwu2x_jtag.cpp'],'int GowinGWU2x::setClkFreq(')
    assert execute_fake(x2,c2)==out
    assert method(files['gowin.cpp'],'bool Gowin::writeSRAM(')==method(gowin,'bool Gowin::writeSRAM(')
    latest={'commit':'501a0daa0dd092f6b3a010128197c7bd99ab565d','bridge_git_blob':'cb2a55f3c9daedda4d7cf18921941691fecb9438','gowin_git_blob':'d0e42e50029f692ca0a6aa67b839b5c34a29c152','identical_26_fake_scenario_results':True,'writeSRAM_method_identical':True}
rows=[line.split(',') for line in out.splitlines()]
frequencies=[dict(request_hz=int(a),software_report_hz=int(b),fake_usb_calls=int(c)) for t,a,b,c in (r for r in rows if r[0]=='freq')]
clockfault=[dict(scenario=int(k),return_hz=int(ret),cached_hz=int(hz),calls=int(c)) for _,k,ret,hz,c in (r for r in rows if r[0]=='clockfault')]
readfault=[dict(scenario=int(k),return_value=int(ret),calls=int(c),status_calls=int(sc),input_calls=int(ic)) for _,k,ret,c,sc,ic in (r for r in rows if r[0]=='readfault')]
print(json.dumps({
    'upstream_master_snapshot':latest,'source_commit':provenance['loader']['commit'],'bridge_git_blob':bsha,'gowin_git_blob':gsha,
    'owner_inventory_archive_sha256':hashlib.sha256(inventory.read_bytes()).hexdigest(),
    'owner_readonly_archive_sha256':hashlib.sha256(owner.read_bytes()).hexdigest(),
    'help_frequency_options':options,'actual_scan_read_report_mhz':1.33,
    'nominal_frequency_cases':frequencies,'clock_fault_cases':clockfault,'read_fault_cases':readfault,
    'scenario_key':{'0':'fake full-length success','1':'fake success with one-byte short OUT','2':'fake success with zero-byte OUT','3':'fake negative OUT error','4':'fake error reading intermediate status endpoint','5':'fake repeated zero-byte IN success'},
    'observations':{'clock_short_out_success':True,'clock_zero_out_success':True,'intermediate_status_error_ignored':True,'zero_progress_read_hits_mock_guard':True,'actual_clock_readback':False},
    'scope':'26 offline scenarios, exact C++ methods and entirely fake USB; no hardware, no bitstream, no real libusb calls; fault injection not evidence of actual cable malfunction'
},indent=2))
