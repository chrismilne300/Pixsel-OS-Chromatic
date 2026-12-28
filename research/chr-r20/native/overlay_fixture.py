"""Build an original synthetic retained prefix + R20 relocated program in memory.
No vendor payload, cart protocol, persistent GBOS or physical access."""
import hashlib
from pathlib import Path
def h(b): return hashlib.sha256(b).hexdigest()
def make():
    linked=Path('linked.gb').read_bytes()
    sym={line.split()[1]:int(line.split()[2],16) for line in Path('linked.noi').read_text().splitlines() if line.startswith('DEF ')}
    assert len(linked)==0x8000
    assert sym['s__CODE']==0x940
    entry=0x8e5
    target=bytearray(linked)
    # Invalidate discarded source prefix to prove it cannot accidentally supply helpers/header.
    target[:0x216]=bytes([0x6b])*0x216
    # DI; mask interrupts; select WRAM bank 1; clear C000-DFFF; set SP and
    # deterministic display control before calling SDCC's relocated C initializer.
    # No retained bootloader state, stack, ISR or low-region startup is required.
    init=bytearray.fromhex('F3 AF EA FF FF E0 0F 3E 01 E0 70 21 00 C0 01 00 20 AF 22 0B 78 B1 20 F9 31 00 E0 AF E0 42 E0 43 E0 41 E0 4A 3E 07 E0 4B 3E C0 E0 40')
    def call(addr): return bytes([0xcd,addr&255,addr>>8])
    init+=call(sym['gsinit'])+call(sym['_main'])+bytes.fromhex('76 18 FD')
    assert len(init)<=0x940-entry
    target[entry:entry+len(init)]=init
    # Entire prefix is synthetic, with all unused and RST/ISR entries poisoned.
    prefix=bytearray([0xd3]*0x216)
    prefix[0x100:0x104]=bytes.fromhex('C3 50 01 00')
    prefix[0x104:0x134]=bytes(range(48)) # original synthetic logo placeholder, bypassed by synthetic boot
    prefix[0x134:0x150]=bytes(28)
    prefix[0x134:0x13f]=b'R20 EMULATR'
    # Model a resident loader's handoff: seed all active WRAM (including C runtime)
    # and unspecified registers, then jump 08E5. This is NOT a copy of vendor code.
    resident=bytes.fromhex('F3 AF EA FF FF E0 0F 3E 01 E0 70 21 00 C0 01 00 20 3E A5 22 0B 78 B1 20 F8 31 66 C6 11 34 12 21 78 56 01 9A BC C3 E5 08')
    prefix[0x150:0x150+len(resident)]=resident
    prefix[0x201]=0
    prefix[0x14d]=(-sum(prefix[0x134:0x14d])-25)&255
    # Compose same 0216-7FFF copy contract and marker. Checksum is a fixture
    # convenience, not evidence about stock header behavior.
    base=bytearray([0x96]*0x8000);base[:0x216]=prefix
    base[0x216:]=target[0x216:]
    base[0x201]=1
    cs=(sum(base[:0x14e])+sum(base[0x150:]))&65535
    prefix[0x14e:0x150]=base[0x14e:0x150]=cs.to_bytes(2,'big')
    assert [i for i in range(0x216) if prefix[i]!=base[i]]==[0x201]
    assert base[0x216:]==target[0x216:]
    assert len(init)==len(base[entry:entry+len(init)]) and base[entry:entry+len(init)]==init
    r=dict(prefix_bytes=0x216,copy_len=0x8000-0x216,entry=entry,marker_addr=0x201,marker_value=1,
      source_prefix_sha256=h(target[:0x216]),retained_prefix_before_sha256=h(prefix),
      retained_prefix_after_sha256=h(base[:0x216]),prefix_changed_offsets=[0x201],
      overlay_sha256=h(target[0x216:]),composed_fixture_sha256=h(base),entry_sha256=h(init),
      main=sym['_main'], gsinit=sym['gsinit'], linked_code_start=sym['s__CODE'],
      data_start=sym['s__DATA'], data_size=sym['l__DATA'], initialized_start=sym['s__INITIALIZED'],
      initializer_start=sym['s__INITIALIZER'], initializer_size=sym['l__INITIALIZER'],
      poison_opcode=0xd3)
    return bytes(base),r
