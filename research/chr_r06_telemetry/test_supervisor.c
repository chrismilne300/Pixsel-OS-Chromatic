#include "supervisor.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct {bool fail;unsigned calls;chr_pad_report last;} mock;
static bool sink(void *p,chr_pad_report r) {
    mock *m=p;m->calls++;m->last=r;return !m->fail;
}
static bool neutral(mock *m) {return !(m->last.bytes[0]|m->last.bytes[1]|m->last.bytes[2]);}
static void setup(chr_supervisor *s,mock *m) {
    memset(s,0,sizeof(*s));memset(m,0,sizeof(*m));
    assert(chr_sup_arm(s,1,CHR_PROOF_ALL,0));
    uint64_t ticket=0;assert(!chr_sup_poll(s,0,&ticket));
    assert(chr_sup_tick(s,0,sink,m));assert(neutral(m));
}
static void active(chr_supervisor *s,mock *m) {
    uint64_t t=0;assert(chr_sup_poll(s,1,&t));assert(t==1);
    assert(!chr_sup_poll(s,1,&t));
    assert(chr_sup_reply(s,1,t,0x208,true,2));
    assert(chr_sup_tick(s,2,sink,m));assert(m->last.bytes[0]==1);
}
static void confirm(chr_supervisor *s,mock *m,uint64_t now) {
    assert(s->state==CHR_SUP_DRAIN&&!chr_sup_release_ok(s));
    uint64_t t;assert(!chr_sup_poll(s,now,&t));
    assert(!chr_sup_neutral_confirmed(s,1,true));
    assert(chr_sup_tick(s,now,sink,m));assert(neutral(m));
    assert(!chr_sup_neutral_confirmed(s,1,false));
    assert(!chr_sup_neutral_confirmed(s,2,true));
    assert(chr_sup_neutral_confirmed(s,1,true));
    assert(chr_sup_release_ok(s));
}
int main(void) {
    chr_supervisor s={0};mock m={0};uint64_t t;
    for(unsigned mask=0;mask<CHR_PROOF_ALL;mask++)
        assert(!chr_sup_arm(&s,1,mask,0));
    assert(chr_sup_release_ok(&s));setup(&s,&m);active(&s,&m);
    assert(chr_sup_poll(&s,3,&t));assert(t==2);
    /* invalid/torn/uncorrelated/menu/duplicate frames revoke active session. */
    assert(!chr_sup_reply(&s,1,t,0x208,false,4));confirm(&s,&m,4);
    assert(!chr_sup_arm(&s,1,CHR_PROOF_ALL,5));
    assert(chr_sup_arm(&s,2,CHR_PROOF_ALL,5));
    assert(chr_sup_tick(&s,5,sink,&m));assert(neutral(&m));
    chr_sup_link_lost(&s);
    assert(!chr_sup_release_ok(&s));assert(!chr_sup_poll(&s,6,&t));
    assert(!chr_sup_tick(&s,6,sink,&m));assert(!chr_sup_arm(&s,3,CHR_PROOF_ALL,6));
    assert(!chr_sup_neutral_confirmed(&s,2,false));
    assert(chr_sup_neutral_confirmed(&s,2,true));
    /* Exhaustive raw words plus malformed/epoch/ticket conditions. */
    for(unsigned raw=0;raw<=0x400;raw++) {
        setup(&s,&m);assert(chr_sup_poll(&s,1,&t));
        bool good=raw<=0x3ff&&(raw&0x300)==0x200;
        assert(chr_sup_reply(&s,1,t,(uint16_t)raw,true,2)==good);
        if(!good) confirm(&s,&m,2);else assert(s.state==CHR_SUP_ACTIVE);
    }
    setup(&s,&m);active(&s,&m);assert(chr_sup_poll(&s,3,&t));
    assert(!chr_sup_reply(&s,1,t-1,0x208,true,4));confirm(&s,&m,4);
    setup(&s,&m);active(&s,&m);assert(chr_sup_poll(&s,3,&t));
    assert(!chr_sup_reply(&s,2,t,0x208,true,4));confirm(&s,&m,4);
    setup(&s,&m);active(&s,&m);assert(chr_sup_poll(&s,3,&t));
    assert(chr_sup_tick(&s,34,sink,&m));assert(neutral(&m)&&s.state==CHR_SUP_DRAIN);
    assert(!chr_sup_reply(&s,1,t,0x208,true,35));
    assert(chr_sup_neutral_confirmed(&s,1,true));
    setup(&s,&m);active(&s,&m);assert(!chr_sup_poll(&s,1,&t));confirm(&s,&m,3);
    setup(&s,&m);active(&s,&m);m.fail=true;assert(!chr_sup_tick(&s,3,sink,&m));
    assert(!chr_sup_tick(&s,4,sink,&m));assert(neutral(&m));assert(!chr_sup_neutral_confirmed(&s,1,true));
    m.fail=false;assert(chr_sup_tick(&s,5,sink,&m));assert(neutral(&m));
    assert(chr_sup_neutral_confirmed(&s,1,true));
    setup(&s,&m);active(&s,&m);chr_sup_stop(&s);confirm(&s,&m,3);
    setup(&s,&m);active(&s,&m);assert(chr_sup_tick(&s,103,sink,&m));assert(neutral(&m));
    printf("PASS: 31 missing-proof combinations, 1025 raw-value cases, neutral-first, single outstanding, wrong epoch/ticket, invalid atomicity, timeout, clock regression, send fail, stop/drain, link loss and stale sample; mocked local sink only\n");
    return 0;
}
