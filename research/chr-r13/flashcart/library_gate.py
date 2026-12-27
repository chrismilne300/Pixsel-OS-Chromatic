"""Host-only cart library contract. Reuses R06 paired-sector root list.
No physical detection, hardware/media operations or ROM loading.
"""
from dataclasses import dataclass
from hashlib import sha256
from chr_r06_fat32_model import FixtureMedia, root_list, ReadFault

# Fabricated host identity; NEVER a physical Kaico or X7 profile.
FIXTURE_ID = sha256(b"CHR-R13 synthetic identity, never a physical cart").hexdigest()
MAX_ROMS = 64
FORMATS = {"GB":"GB", "GBC":"GBC", "SMS":"SMS", "NES":"NES", "GG":"GG", "LNX":"LYNX"}

@dataclass(frozen=True)
class Rom:
    alias: str
    system: str
    size: int
    note: str

@dataclass(frozen=True)
class Ticket:
    epoch: int
    serial: int

class Library:
    def __init__(self):
        self.epoch=0; self.serial=0; self.status="NO CARTRIDGE"
        self.present=False; self.identity=None; self.ticket=None
        self.entries=(); self.authorized=False; self.game_active=False

    def observe(self,present,digest=None,*,game_active=False):
        valid=type(digest) is str and len(digest)==64 and all(x in "0123456789abcdef" for x in digest)
        new_id=digest if (present and valid) else None
        # Invalidate generation on removal, identity change or gameplay.
        if (bool(present),new_id,bool(game_active)) == (self.present,self.identity,self.game_active):
            return
        self.epoch+=1; self.ticket=None; self.entries=(); self.authorized=False
        self.present=bool(present); self.identity=new_id; self.game_active=bool(game_active)
        if not self.present:self.status="NO CARTRIDGE"
        elif self.game_active:self.status="NATIVE GAMEPLAY"
        elif self.identity!=FIXTURE_ID:self.status="CARTRIDGE DETECTED - NATIVE MODE"
        elif self.ticket:self.status="SCANNING FIXTURE"
        elif self.entries:self.status="ROM LIBRARY - FIXTURE"
        else:self.status="FLASHCART FIXTURE - READ ONLY"

    def allow_fixture_session(self):
        self.authorized=self.present and self.identity==FIXTURE_ID and not self.game_active
        return self.authorized

    def begin(self):
        if not (self.authorized and self.present and self.identity==FIXTURE_ID and not self.game_active) or self.ticket:
            return None
        self.serial+=1; self.ticket=Ticket(self.epoch,self.serial); self.entries=()
        self.status="SCANNING FIXTURE"
        return self.ticket

    def complete(self,ticket,media,kind):
        if ticket is None or self.ticket!=ticket or ticket.epoch!=self.epoch or not self.authorized or self.game_active:
            return False
        self.ticket=None
        try:
            if type(media) is not FixtureMedia:raise ReadFault("fixture only")
            records=root_list(media,kind)
            out=[]
            for row in records:
                if row.directory or not row.size:continue
                ext=row.alias.rpartition(".")[2]
                if ext not in FORMATS:continue
                if len(out)>=MAX_ROMS:raise ReadFault("library capacity")
                out.append(Rom(row.alias,FORMATS[ext],row.size,"extension only - not boot-qualified"))
            self.entries=tuple(sorted(out,key=lambda row:row.alias))
            self.status="ROM LIBRARY - FIXTURE"
            return True
        except ReadFault:
            self.entries=(); self.authorized=False; self.status="READ FAILED - NATIVE MODE"
            return False
