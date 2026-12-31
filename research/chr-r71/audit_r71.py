#!/usr/bin/env python3
"""Static exact-source checks + executable abstract state models; not HDL/PnR."""
import argparse,hashlib,json,re,itertools,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('r67a',type=Path);p.add_argument('upstream',type=Path);p.add_argument('candidate',type=Path);a=p.parse_args()
base=a.r67a; c=a.candidate; old=lambda f:(base/f).read_text();new=lambda f:(c/f).read_text()
def section(s,b,e):return s[s.index(b):s.index(e,s.index(b))]
with tempfile.TemporaryDirectory() as d:
    subprocess.run(['python3',str(Path(__file__).with_name('generate_r71.py')),str(base),str(a.upstream/'esp32t/src/rtl/BSP/system_monitor.sv'),d],check=True)
    assert all((Path(d)/f.name).read_bytes()==f.read_bytes() for f in c.iterdir() if f.is_file())
t=new('top.v');u=new('usbuvcuart_top.v');mon=new('system_monitor.sv');cart=new('cartio_top.v')
def ports(s):
    return dict(re.findall(r'\.([a-zA-Z0-9_]+)\s*\(\s*([^()]*)\s*\)',s))
top_ports=ports(section(t,'    usbuvcuart_top #(','    wire hAdc'))
expected={'DEFAULT_SCALE_2X':'UVC_DEFAULT_SCALE_2X','CLK_24MHz':'CLK_24MHz','pClk':'PHY_CLKOUT','usblocked':'','debugs':'debugs','usb_dxp_io':'usb_dxp_io','usb_dxn_io':'usb_dxn_io','usb_rxdp_i':'usb_rxdp_i','usb_rxdn_i':'usb_rxdn_i','usb_pullup_en_o':'usb_pullup_en_o','usb_term_dp_io':'usb_term_dp_io','usb_term_dn_io':'usb_term_dn_io','cartio_stream_reset':'CARTIO_STREAM_RESET','cartio_tx_flush':'CARTIO_TX_FLUSH','cartio_tx_dval':'CARTIO_TX_DVAL','cartio_tx_data':'CARTIO_TX_DATA','cartio_rx_rdy':'CARTIO_RX_RDY','cartio_rx_dval':'CARTIO_RX_DVAL','cartio_rx_data':'CARTIO_RX_DATA','ERST':'usbrst | POWER_ON_FPGA'}
assert {k:v.strip() for k,v in top_ports.items()}==expected,(top_ports,expected)
assert 'assign ESP32_IO0 = 1\'b1;' in t and 'assign ESP32_MCU_D4 = 1\'b1;' in t
assert t.count('ESP32_MCU_D3')==1 and t.count('ESP32_MCU_D4')==2 and t.count('ESP32_IO0')==2
assert not any(x in t for x in ['UART_DTR','UART_RXD(UART_TXD)','UART_RTS(UART_RTS)','ESP32_EN_INT'])
# Exact retained native monitor, UART2, QSPI memory, cartridge I/O and outer board pin wiring.
for b,e in [('    wire cartridge_ready;','    emu_system_top u_emu_system_top'),('    mem_system_top #(ISSIMU)','    wire IR_RX_FILTER;'),('    system_monitor u_system_monitor(','    // Identity endpoint'),('    UART2\n','    assign I2S_BCLK')]:
    assert section(t,b,e)==section(old('top.v'),b,e),b
for x in ['assign CART_PWR_EN = 1\'b0;','assign CART_CTRL_OE = 1\'b0;','assign core_cart_d_in = 8\'b0;','assign cartridge_ready = 1\'b0;']: assert x in t
assert ports(section(t,'    cartio_top u_cartio(','endmodule'))==ports(section(old('top.v'),'    cartio_top u_cartio(','endmodule'))
head=section(u,'module usbuvcuart_top','    wire [7:0] PHY_DATAOUT;')
for name in ['hClk','video_clk','video_valid','video_pixel','UART_TXD','UART_RXD','playerNum','left','right']:assert not re.search(r'\b'+name+r'\b',head),name
core=u[:u.index('\nendmodule')]
for inst in ['usbuac_ep audio_ep','uvc_capture capture','uvc_packetizer capture_packets','u_UART\n',' usb_fifo\n']:assert inst not in core,inst
assert '.playerNum              (8\'d0)' in core and '.VERSIONBCD  (16\'h0271)' in core and '.PRODUCTSTR_LEN (21)' in core
assert '.PRODUCTSTR ("PIXSEL R71 ID (DEBUG)")' in core
assert core.count('.reset       (cartio_stream_reset)')==2
for x in ['wire cartio_block = RESET_IN || usb_busreset || !usb_online || usb_suspend || !usb_highspeed;', 'assign cartio_stream_reset = cartio_block || !(&cartio_release);','wire cartio_permit = !cartio_stream_reset;','wire cartio_rxcommit = cartio_selected && cartio_permit && usb_rxpktval;','wire cartio_txcommit = cartio_selected && cartio_permit && usb_txpktfin;', '.wr_val_i    (cartio_tx_dval && cartio_permit)', '.wr_commit_i (cartio_rxcommit)', '.rd_commit_i (cartio_txcommit)', 'assign cartio_rxfifo_pop = !cartio_stream_reset &&','assign cartio_rxfifo_rxrdy = cartio_permit &&','cartio_txcork <= cartio_txfifo_count == 13\'d0;']:assert x in core,x
assert 'cartio_tx_since_flush' not in core
assert "DEBUG = 1'd1;" in mon and "MINOR = 6'd7;" in mon and "MAJOR = 6'd0;" in mon
orig=(a.upstream/'esp32t/src/rtl/BSP/system_monitor.sv').read_text()
assert mon.replace("DEBUG = 1'd1;","DEBUG = 1'd0;").replace("MINOR = 6'd7;","MINOR = 6'd14;").replace("MAJOR = 6'd0;","MAJOR = 6'd18;")==orig
identity=''.join(re.findall(r'identity_byte = "(.)";',cart))
assert identity=='PIXSEL-R71-ID'
# Model actual permit expression, all state/input cases: not analog timing or compiled HDL.
cases=0
for state in range(4):
 for rst,bus,online,suspend,hs,rxact,txact in itertools.product((0,1),repeat=7):
    block=rst or bus or not online or suspend or not hs
    permit=not(block or state!=3)
    nextstate=0 if block else state if state==3 else ((state&1)<<1)|int(not(rxact or txact))
    assert not permit if block or state!=3 else permit
    if block:assert nextstate==0
    elif state!=3 and (rxact or txact):assert nextstate!=3
    for ep in range(16):
       selected=ep==6
       e=bool(selected and permit);assert not e if ep!=6 or not permit else e
       cases+=1
# Simulated clock count for exact native boot delay, loss at boundary states.
def mcu(lock,rel,cnt,shift,en):
    if not lock:return (0,0,0,0)
    nr=((rel&1)<<1)|1
    if not rel&2:return (nr,0,0,0)
    return (nr,(cnt+1)&4095,((shift<<1)|1)&255 if cnt==0 else shift,shift>>7 if cnt==0 else en)
s=(0,0,0,0);n=0
while not s[3]:s=mcu(1,*s);n+=1;assert n<=32771
assert n==32771 and mcu(0,*s)==(0,0,0,0)
result={'checkpoint':'CHR-R71','candidate_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(c.iterdir()) if f.is_file()},'exact_regeneration':True,'usb_port_whitelist_count':len(expected),'native_subsystem_blocks_unchanged':['cartridge_interface','mem_system_top','system_monitor','UART2','cartio_top instantiation'],'permit_mux_model_cases':cases,'mcu_enable_release_model_gclk_edges':n,'identity':identity,'version':'0.7 debug; USB bcdDevice 0x0271','hardware_calls':0,'limitations':['source-text and abstract model checks, not actual HDL simulation','opaque controller status and packet timing assumptions unqualified','retained QSPI/PSRAM and board strap electrical behavior not proved','not firmware approval']}
print(json.dumps(result,indent=2))
