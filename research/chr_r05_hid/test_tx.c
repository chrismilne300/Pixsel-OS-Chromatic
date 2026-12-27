#include "tx_policy.h"
#include <assert.h>
#include <stdio.h>
typedef struct { unsigned calls; bool fail; chr_pad_report last; } mock;
static bool sink(void *ctx, chr_pad_report r) {
    mock *m=ctx; ++m->calls; m->last=r; return !m->fail;
}
static void neutral(mock *m) { assert(!(m->last.bytes[0]|m->last.bytes[1]|m->last.bytes[2])); }
int main(void) {
    chr_tx_policy s={0}; mock m={0};
    for(unsigned i=0;i<8;i++) {
        chr_tx_session(&s,1,i&1,i&2,i&4);
        if(i!=7) { assert(!chr_tx_tick(&s,1,sink,&m)); assert(!chr_tx_sample(&s,0x208,1)); }
    }
    assert(!m.calls);
    assert(!chr_tx_sample(&s,0x208,2));
    assert(chr_tx_tick(&s,2,sink,&m)); neutral(&m);
    assert(chr_tx_sample(&s,0x228,3));
    assert(chr_tx_tick(&s,3,sink,&m)); assert(m.last.bytes[0]==1 && m.last.bytes[1]==127);
    assert(chr_tx_tick(&s,104,sink,&m)); neutral(&m);
    assert(!chr_tx_sample(&s,0x400,105));
    assert(chr_tx_tick(&s,105,sink,&m)); neutral(&m);
    assert(chr_tx_sample(&s,0x208,106));
    m.fail=true; assert(!chr_tx_tick(&s,106,sink,&m));
    assert(!chr_tx_sample(&s,0x208,107));
    assert(!chr_tx_tick(&s,107,sink,&m)); neutral(&m);
    m.fail=false; assert(chr_tx_tick(&s,108,sink,&m)); neutral(&m);
    assert(chr_tx_sample(&s,0x208,109));
    assert(chr_tx_tick(&s,109,sink,&m)); assert(m.last.bytes[0]==1);
    assert(chr_tx_sample(&s,0x108,110)); assert(chr_tx_tick(&s,110,sink,&m)); neutral(&m);
    chr_tx_session(&s,1,false,true,true);
    unsigned calls=m.calls; assert(!chr_tx_tick(&s,111,sink,&m)); assert(m.calls==calls);
    chr_tx_session(&s,2,true,true,true);
    assert(!chr_tx_sample(&s,0x208,112)); assert(chr_tx_tick(&s,112,sink,&m)); neutral(&m);
    assert(chr_tx_sample(&s,0x208,113));
    chr_tx_session(&s,3,true,true,true);
    assert(!chr_tx_sample(&s,0x208,114)); assert(chr_tx_tick(&s,114,sink,&m)); neutral(&m);
    chr_tx_session(&s,3,true,false,true); assert(!chr_tx_tick(&s,115,sink,&m));
    puts("PASS: readiness 8 combinations; neutral-first, fresh sample, timeout, invalid, failure/retry, menu, disconnect, epoch change, authorization revoke");
}
