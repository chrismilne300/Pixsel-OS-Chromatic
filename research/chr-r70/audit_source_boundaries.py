#!/usr/bin/env python3
"""Replay source boundary findings on the exact fetched source bytes.
No device interaction; conceptual QSPI schedule not a silicon simulation.
"""
import argparse,hashlib,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('sources',type=Path);p.add_argument('source_receipt',type=Path);p.add_argument('r67a_patch',type=Path);p.add_argument('system_monitor',type=Path);a=p.parse_args()
receipt=json.loads(a.source_receipt.read_text())
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
for x in receipt['verified_git_blobs']:
    b=(a.sources/x['group']/Path(x['path']).name).read_bytes()
    assert blob(b)==x['blob_sha'],x
def read(group,file):return (a.sources/group/file).read_text()
def has(s,*needles): assert all(x in s for x in needles),[x for x in needles if x not in s]
def exact(path,sha):
    data=path.read_bytes();assert hashlib.sha256(data).hexdigest()==sha
    return data.decode().replace('\r\n','\n')
top=exact(a.r67a_patch/'top.v','74aeac0771a12bf530bf10a5257be4a3938051b570e311901a96579ddabc18f2')
usb=exact(a.r67a_patch/'usbuvcuart_top.v','ebfbbd52b25881db3b38c7e10721f4eab141899eb3e8425c340605cfb432957c')
g=read('loader','gowin.cpp');main=read('loader','main.cpp')
has(g,'if (prg_type == Device::WR_FLASH)','_mode = Device::MEM_MODE','if (is_gw5a && _mode == Device::FLASH_MODE)','} else if (_mode == MEM_MODE) {\n\t\tprogramSRAM();')
family=g[g.index('case 0x0001081b:'):g.index('return true;',g.index('case 0x0001081b:'))]
has(family,'case 0x0001281b:','skip_checksum = true;','is_gw5a = true;')
program=g[g.index('void Gowin::programSRAM()'):g.index('void Gowin::program(unsigned')]
has(program,'reset();','if (!eraseSRAM())\n\t\treturn;','if (!writeSRAM(_fs->getData(), _fs->getLength()))\n\t\treturn;','if (!skip_checksum)\n\t\tcheckCRC();')
reset=g[g.index('void Gowin::reset()'):g.index('void Gowin::programFlash()')]
has(reset,'send_command(RELOAD);','send_command(NOOP);')
erase=g[g.index('bool Gowin::eraseSRAM()'):g.index('inline void Gowin::spi_gowin_write')]
has(erase,'bool must_loop = is_gw5a;','} while(must_loop);','loop++')
has(main,'else if (result.count("write-sram"))','args->prg_type = Device::WR_SRAM;','if (args.reset)\n\t\tfpga->reset();')
has(g,'if (status_reg & STATUS_DONE_FINAL)','CRC check : FAIL','CRC check: Success')
# Source ownership and clock boundary checks, not waveform measurements.
has(top,'ESP32_EN_INT <= ~UART_RTS;','ESP32_IO0_INT <= (DTRRTS == 2\'b00);','ESP32_MCU_D4 <= UART_RXD;','UART_TXD     <= ESP32_MCU_D3;','.video_clk(hClk)','.playerNum({4\'d0, system_control[7:4]})')
has(usb,'assign cartio_stream_reset = RESET_IN | usb_busreset;','wire   RESET_N = pll_locked&~ERST;','always@(posedge pClk, negedge RESET_N)','sample <= {right, left};','delay #(.DELAY(2)) sync_g')
uvc=read('fork','uvc_capture.v')
has(uvc,'wire bank_free = published[write_bank] == consumed_sync[write_bank];','first_line[write_bank] <= write_y == 0;','published[write_bank] <= ~published[write_bank];','published_meta <= published;','published_sync <= published_meta;','consumed_meta <= consumed;','consumed_sync <= consumed_meta;','consumed[read_bank] <= published_sync[read_bank];')
desc=read('fork','usb_descriptor_video.v')
has(desc,'playerNum_prev <= playerNum;','if(playerNum_prev != playerNum)','descrom[10] <= playerNum;')
qs=read('fork','qspi_slave.v');b=read('fork','mm_burst_write.v');arb=read('fork','MultiPortRamCtrl.vhd');mcu=read('mcu','main.c')
has(qs,'(qCycleCount >= 11) && (qCycleCount <= 42)','qAddress <= {qAddress[30:0], QSPI_MOSI};')
has(b,'assign xAddress = qAddress[22:0];','.WrClk(~QSPI_CLK)','.RdClk(xClk)','xCS_sr <= {xCS_sr[2:0], QSPI_CS};')
has(arb,'req_latched(i) <= \'1\';','addr          <= RAMIn_addr(activeIndex);','when WAITRAM =>','if (done = \'1\') then')
has(mcu,'spi_device_queue_trans(spi, &trans[x], portMAX_DELAY);','.clock_speed_hz=40*1000*1000','trans[x].addr = x*BYTESPERXFER;')
# Abstract schedule only: old QSPI transaction complete, address changes during
# a second transaction before queued request is ever accepted by an arbiter.
# No hardware event or actual arbitration duration claimed.
old=0x400;following=0x800;address=old & 0xffffffff
t_next_start_ns=200
first_address_bit_ns=t_next_start_ns+11*25
samples=[]
for capture_ns in (100,first_address_bit_ns+1,1000,2000):
    addr=address
    shifted=0
    for k in range(32):
        if first_address_bit_ns+k*25<=capture_ns:
            addr=((addr<<1)|((following>>(31-k))&1))&0xffffffff;shifted+=1
    samples.append({'hypothetical_capture_ns_after_old_transaction':capture_ns,'next_address_bits_already_shifted':shifted,'captured_physical_address_22_0':f'0x{addr&0x7fffff:06x}','expected_old_address':f'0x{old:06x}','match':(addr&0x7fffff)==old})
assert samples[0]['match'] and any(not x['match'] for x in samples[1:])
sysmon=a.system_monitor.read_text()
has(sysmon,"DEBUG = 1'd0;","MINOR = 6'd14;","MAJOR = 6'd18;")
fw=read('mcu','fw.c')
has(fw,'_Ctx.FPGA_IsDebugBuild ? " (dbg)"','\\"fpga\\": \\"%d.%d\\"')
out={'source_blobs_verified':len(receipt['verified_git_blobs']),'candidate_source_sha_verified':2,'loader_sw_checksum_skips_gw5a':True,'loader_zero_exit_not_sufficient':True,'loader_gw5a_erase_loop_requires_host_timeout':True,'identity_endpoint_single_domain':True,'usb_to_mcu_control_crossing':'retained; USB host RTS/DTR and UART data can reach MCU EN/BOOT/serial pins; not needed for identity test','video_capture':'bundled bank metadata plus synchronized publication/consumption; physical timing/reset not proved','audio_crossing':'32-bit direct sample path; clock edge sync alone does not demonstrate multi-bit atomicity','qspi_crossing':'dual-clock data FIFO plus directly bundled QSPI address and separate CS synchronizer; no address snapshot at request latch found','qspi_hypothetical_schedule':samples,'version_identity_conflict':{'candidate_reports':'18.14, debug=0','owner_stock_reports':'18.14','MCU_version_json_omits_debug_bit':True,'updater_behavior':'not qualified for this diagnostic; vendor explicitly recommends changing version'},'hardware_calls':0}
print(json.dumps(out,indent=2))
