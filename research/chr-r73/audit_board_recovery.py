#!/usr/bin/env python3
"""Offline board/recovery evidence from exact pinned sources and owner logs."""
import argparse, hashlib, json, re
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('manifest',type=Path);p.add_argument('source_dir',type=Path)
p.add_argument('r71_diagnostics',type=Path);p.add_argument('compiler_stdout',type=Path)
p.add_argument('prior_sources',type=Path);p.add_argument('process_config',type=Path)
a=p.parse_args()
m=json.loads(a.manifest.read_text())['targets']
stock={e['path']:e for e in m['stock']['inputs']}
fork={e['path']:e for e in m['fork_reference']['inputs']}
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest()
def pinned(group,full):
    e=(stock if group=='stock' else fork)[full]
    b=(a.source_dir/group/Path(full).name).read_bytes()
    assert len(b)==e['size'] and blob(b)==e['sha1']
    return b.decode(),e['sha1']
def univ(s):return s.replace('\r\n','\n')
st,sth=pinned('stock','esp32t/src/top.v')
sm,smh=pinned('stock','esp32t/src/rtl/BSP/system_monitor.sv')
au,auh=pinned('stock','esp32t/src/rtl/BSP/aud_system_top_8_16.sv')
sc,sch=pinned('stock','esp32t/src/rtl/EMU/cartridge_interface.v')
fc,fch=pinned('fork_reference','esp32t/src/rtl/EMU/cartridge_interface.v')
ps,psh=pinned('stock','esp32t/src/rtl/BSP/PSRAMController.vhd')
dm=json.loads((a.r71_diagnostics/'Diagnostic-Delta-R07.json').read_text())
for e in dm['source_deltas']:
    b=(a.r71_diagnostics/e['payload']).read_bytes()
    assert hashlib.sha256(b).hexdigest()==e['patched_sha256']
top=univ((a.r71_diagnostics/'patch/top.v').read_text())
mon=univ((a.r71_diagnostics/'patch/system_monitor.sv').read_text())
st,sm=map(univ,(st,sm))
# Exact stock monitor after reversing only version changes.
mon=re.sub(r'package fpga_fw_version;\n.*?endpackage\n','',mon,count=1,flags=re.S)
mon=mon.replace("1'd0,  // 1 bit reserved,\n        1'(fpga_fw_version::DEBUG),\n        6'(fpga_fw_version::MINOR),\n        6'(fpga_fw_version::MAJOR)","1'd0,  // 1 bit reserved\n        1'd0,  // 1 bit debug,\n        6'd14, // 6 bits minor version\n        6'd18  // 6 bits major version")
assert mon==sm
def instance(text,name):
    return re.search(r'(?m)^\s*'+re.escape(name)+r'\s*\(.*?^    \);',text,re.S).group()
assert instance(st,'aud_system_top_8_16 u_aud_system_top')==instance(top,'aud_system_top_8_16 u_aud_system_top')
for phrase in ('assign CHG_EN_FPGA = 1\'b1;','wire appear_off = emulator_was_reset | POWER_ON_FPGA;','assign FPGA_LED_EN = !POWER_ON_FPGA;'):
    assert phrase in top and phrase in st
same={}
for k in ('aud_system_top_8_16.sv','i2c_master_8_16.sv','polling_master_8_16.v','tlv320_init.v','tlv320regs.hex','adc_wrap.v','gowin_adc.v','PSRAMController.vhd','qspi_slave.v','MultiPortRamCtrl.vhd','mm_burst_write.v','mem_system_top.sv'):
    keys=[x for x in stock if x.endswith('/'+k)]
    assert len(keys)==1,keys
    path=keys[0]
    assert stock[path]['sha1']==fork[path]['sha1']
    same[path]=stock[path]['sha1']
assert 'New boards pull VERSION_DET low; legacy boards use its weak pull-up.' in au
assert "has_tempsensor <= !version_sync[1]" in au
assert "assign CART_PWR_EN = 1'b0;" in top and "assign CART_CTRL_OE = 1'b0;" in top
assert "wire drive_low = !legacy && state == OFF;" in fc
assert 'if (!version_valid[2]) legacy <= version_sync[1];' in fc

conf=a.process_config.read_bytes()
key='esp32t/impl/evt1_x2_process_config.json'
assert blob(conf)==stock[key]['sha1']==fork[key]['sha1']
cfg=json.loads(conf)
opts={'use_jtag_as_gpio':0,'use_mspi_as_gpio':1,'use_mode_as_gpio':0,'use_ready_as_gpio':0,'use_done_as_gpio':0,
      'bit_security':1,'bit_crc_check':1,'hotboot':0,'user_code':'1337D00D','multi_boot':0,'mspi_jump':0,'bg_programming':'jtag_sspi_qsspi'}
log=a.compiler_stdout.read_text(errors='replace')
assert 'R07-20261231-194018-92aed9c9' in log
for k,v in opts.items():
    assert re.findall(r'^IDE option: -'+re.escape(k)+r' (\S+)\s*$',log,re.M)==[str(v)],k
assert cfg['SECURITY_BIT'] and not cfg['JTAG'] and cfg['CRC_CHECK'] and not cfg['COMPRESS']
# Exact upstream loader sources are the previous source receipts (not the Windows executable).
loader=a.prior_sources/'loader'
g=(loader/'gowin.cpp').read_bytes()
main=(loader/'main.cpp').read_bytes()
fs=(loader/'fsparser.cpp').read_bytes()
sf=(a.source_dir/'loader/spiFlash.cpp').read_bytes()
assert blob(g)=='4c25190837300d599ba94ae27d250d6b6377bd45'
assert blob(main)=='2fed5fb58ba1a7ffade4d0e62d3a3dc0c4464329'
assert blob(fs)=='19820763b897696da6094b5d12bb0a1904de5d1b'
assert blob(sf)=='9d5755411aebe6755f8d1502616bea0b4c22c509'
g,main,fs,sf=[b.decode() for b in (g,main,fs,sf)]
def between(s,start,end):return s[s.index(start):s.index(end,s.index(start)+len(start))]
dump=between(g,'bool Gowin::dumpFlash','void Gowin::gw2a_force_state')
prepare=between(g,'bool Gowin::prepare_flash_access','bool Gowin::post_flash_access')
post=between(g,'bool Gowin::post_flash_access','int Gowin::spi_put_gw5a')
assert dump.index('prepare_flash_access()')<dump.index('SPIFlash flash(this, false, _verbose)')<dump.index('flash.dump(')<dump.index('post_flash_access()')
assert prepare.index('reset()')<prepare.index('eraseSRAM()')<prepare.index('gw5a_enable_spi()')
assert post.index('gw5a_disable_spi()')<post.index('reset()')
assert 'fpga->dumpFlash(args.offset, args.file_size);' in main
read=between(sf,'int SPIFlash::read(','bool SPIFlash::dump')
sdump=between(sf,'bool SPIFlash::dump','bool SPIFlash::prepare_flash')
assert 'FLASH_READ' in read and 'FLASH_4READ' in read and 'spi_put(read_cmd' in read
assert 'read(base_addr + i' in sdump and 'fwrite(data.c_str()' in sdump and 'fopen(filename.c_str(), "wb")' in sdump
assert not re.search(r'\b(?:write_enable|erase_and_prog|bulk_erase|disable_protection)\s*\(',dump+prepare+post+read+sdump)
assert 'case 0x0B: /* only present when bit_security is set */' in fs
assert 'new FsParser(_filename, _mode == Device::MEM_MODE, _verbose)' in g
assert 'case 0x0001281b: /* GW5A-25 */' in g and 'skip_checksum = true;' in g
out={'checkpoint':'CHR-R73','owner_board_family_self_report':'later 2025–2026 model; exact PCB/electrical strap not measured',
     'owner_power_source_self_report':'official ModRetro rechargeable pack',
     'source_blobs':{'stock_top':sth,'stock_monitor':smh,'stock_audio_charger':auh,'stock_cart_interface':sch,
                     'fork_cart_interface':fch,'stock_psram_controller':psh,'loader_spi_flash':blob((a.source_dir/'loader/spiFlash.cpp').read_bytes())},
     'stock_monitor_equal_except_version':True,'top_charger_instance_exactly_equal':True,
     'same_stock_and_fork_source_blobs':same,'candidate_cart_power_oe_constant_zero':True,
     'expected_later_board_strap':'VERSION_DET=0, based on source not actual hardware measurement',
     'build_options_observed':opts,'security_readback':'R07 security enabled; UG714 section 4.4 data readback unavailable after secured configuration',
     'jtag_pin_configuration':'JTAG not repurposed by build option, does not establish physical access after candidate',
     'usercode':'stock inherited 1337D00D, not unique candidate identifier',
     'external_flash_dump_source':{'resets_fpga':True,'erases_volatile_sram':True,'enters_spi_mode':True,'resets_and_powers_up_spi_flash':True,
           'read_commands_and_host_file_write':True,'releases_spi_mode_and_reloads':True,
           'main_ignores_dump_return':True,'classification':'STATE_ALTERING_NOT_LIVE_READ_ONLY','physical_operation_qualified':False},
     'remaining':['actual FS headers and packed stream hashes','installed nonvolatile flash image/layout/independent recovery',
                 'board physical power and reset qualification','opaque reset coherence','native QSPI crossing physical coverage'],
     'firmware_loaded':False,'hardware_authorized':False,'device_calls':0}
print(json.dumps(out,indent=2))
