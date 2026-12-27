#include "pad.h"
#include <stddef.h>

void chr_pad_set_session(chr_pad_session *s, bool enabled, bool subscribed) {
    if(!s) return;
    if(s->enabled!=enabled || s->subscribed!=subscribed || !enabled || !subscribed) {
        s->fresh=false;
        s->raw=0;
        s->sample_ms=0;
    }
    s->enabled=enabled;
    s->subscribed=subscribed;
}
bool chr_pad_sample(chr_pad_session *s, uint16_t raw, uint64_t now_ms) {
    if(!s) return false;
    if(!s->enabled || !s->subscribed || raw>0x3ffu ||
        (s->fresh && now_ms<s->sample_ms)) {
        s->fresh=false;
        s->raw=0;
        return false;
    }
    s->raw=raw;
    s->sample_ms=now_ms;
    s->fresh=true;
    return true;
}
chr_pad_report chr_pad_current(const chr_pad_session *s, uint64_t now_ms) {
    chr_pad_report r={{0,0,0}};
    if(!s || !s->enabled || !s->subscribed || !s->fresh ||
        now_ms<s->sample_ms || now_ms-s->sample_ms>CHR_PAD_MAX_AGE_MS) return r;
    uint16_t raw=s->raw;
    /* Pinned system_monitor.sv:469-481.
     * bit9 menuDisabled (1 = closed); bit8 alternate menu state. */
    if((raw&0x300u)!=0x200u) return r;
    /* Provisional generic HID numbering (not a BlueRetro output mapping):
     * button1 A, button2 B, button3 Select, button4 Start, 5..8 unused.
     * D-pad axes range -127..127, opposite directions cancel. */
    r.bytes[0]=(uint8_t)(((raw>>3)&1u)|(((raw>>2)&1u)<<1)|
        (((raw>>1)&1u)<<2)|((raw&1u)<<3));
    unsigned right=(raw>>5)&1u, left=(raw>>6)&1u;
    unsigned down=(raw>>7)&1u, up=(raw>>4)&1u;
    r.bytes[1]=(right==left)?0:(right?0x7f:0x81);
    r.bytes[2]=(down==up)?0:(down?0x7f:0x81);
    return r;
}
