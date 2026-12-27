/* Reuse the exact parser observer and fixture frame helpers from the prior
 * session test (private to this TU); execute a separate MD integration matrix.
 * No hardware/HIDD calls, only the exact normalized-to-hat transport call. */
#define main chr_r10_legacy_fixture_main
#include "test_session.c"
#undef main
#include "md_transport.h"
typedef struct { bool deliver; unsigned calls; uint8_t value[2]; } md_sink_state;
static bool md_sink(void *p,unsigned map,unsigned id,uint8_t *value,size_t len){
    md_sink_state *d=p;
    assert(map==0 && id==1 && len==2 && value && !(value[0]&0xf0) && value[1]<=8);
    memcpy(d->value,value,len);d->calls++;return d->deliver;
}
/* Session's tick must execute first, including sync_state. Calling chr_md_tick
 * directly on s.receiver would bypass route invalidation after fault. */
static bool normalized_sink(void *p,chr_pad_report report){
    return chr_md_send_normalized(md_sink,p,report);
}
static bool md_neutral(const md_sink_state *d){return d->value[0]==0 && d->value[1]==8;}
static void md_start(chr_r10_session *s,md_sink_state *d,uint64_t epoch,uint64_t ms){
    chr_r10_qualification q=qualification(s->token_last);
    assert(chr_r10_negotiate(s,&q) && chr_r10_arm(s,epoch,CHR_PROOF_ALL,ms));
    uint8_t frame_buf[12];unsigned before=d->calls;
    for(unsigned k=0;k<3;k++){
        assert(chr_r10_tick(s,ms+k,normalized_sink,d) && md_neutral(d));
        assert(!chr_r10_poll(s,ms+k,frame_buf,sizeof(frame_buf)));
    }
    assert(d->calls==before+3 && !chr_r10_peer_ready(s,epoch,false));
    assert(chr_r10_peer_ready(s,epoch,true)); // independent fixture witness only
}
static void md_drain(chr_r10_session *s,md_sink_state *d,uint64_t epoch,uint64_t ms){
    assert(!s->mapped && s->receiver.sup.state==CHR_SUP_DRAIN);
    assert(!chr_r10_remote_neutral(s,epoch,true));
    assert(chr_r10_tick(s,ms,normalized_sink,d) && md_neutral(d));
    assert(!chr_r10_remote_neutral(s,epoch,false));
    assert(chr_r10_remote_neutral(s,epoch,true));
}
int main(void){
    chr_r10_session s={0};md_sink_state d={.deliver=true};
    uint8_t b[16];
    md_start(&s,&d,1,0);
    for(unsigned raw=0;raw<256;raw++){
        uint64_t ms=10+raw,t=request(&s,ms);
        size_t n=frame(b,0x0a,10,t,(uint16_t)(0x200|raw));
        feed(&s,b,6,ms);assert(s.mapped && !idle());
        feed(&s,b+6,n-6,ms);assert(!s.mapped && idle());
        assert(chr_r10_tick(&s,ms,normalized_sink,&d));
        int x=(int)((raw>>5)&1)-(int)((raw>>6)&1),y=(int)((raw>>7)&1)-(int)((raw>>4)&1);
        unsigned want=8;
        if(y<0)want=x<0?7:x>0?1:0;
        else if(y>0)want=x<0?5:x>0?3:4;
        else if(x<0)want=6;else if(x>0)want=2;
        unsigned btn=((raw>>3)&1)|(((raw>>2)&1)<<1)|(((raw>>1)&1)<<2)|((raw&1)<<3);
        assert(d.value[0]==btn && d.value[1]==want);
    }
    assert(samples==256 && d.calls==259 && s.token_last==256);
    // Duplicate while holding input drives exact MD null state, not 3-byte zero.
    feed(&s,b,14,266);md_drain(&s,&d,1,266);
    md_start(&s,&d,2,270);
    uint64_t t=request(&s,274);assert(t==257);
    size_t n=frame(b,0x0a,10,t,0x228);
    feed(&s,b,n,274);assert(chr_r10_tick(&s,274,normalized_sink,&d));
    assert(d.value[0]==1 && d.value[1]==2);
    // Next reply partial: timeout sync must clear actual wire mapping.
    t=request(&s,275);n=frame(b,0x0a,10,t,0x228);feed(&s,b,5,275);
    assert(!idle() && s.mapped);
    assert(chr_r10_tick(&s,306,normalized_sink,&d)&&md_neutral(&d));
    assert(!s.mapped && s.receiver.sup.state==CHR_SUP_DRAIN);
    assert(chr_r10_remote_neutral(&s,2,true));
    chr_r10_qualification q=qualification(s.token_last);
    assert(!q.parser_idle && !chr_r10_negotiate(&s,&q));
    feed(&s,b+5,n-5,307);assert(idle()&&!s.lease);
    // Transport sink failure with held report -> route invalidation and neutral
    // attempts only; no release before local accepted neutral / external proof.
    md_start(&s,&d,3,310);t=request(&s,314);
    n=frame(b,0x0a,10,t,0x228);feed(&s,b,n,314);
    assert(chr_r10_tick(&s,314,normalized_sink,&d)&&!md_neutral(&d));
    t=request(&s,315);assert(s.mapped);d.deliver=false;
    assert(!chr_r10_tick(&s,315,normalized_sink,&d));
    assert(!s.mapped && s.receiver.sup.state==CHR_SUP_DRAIN);
    assert(!chr_r10_tick(&s,316,normalized_sink,&d)&&md_neutral(&d));
    assert(!chr_r10_remote_neutral(&s,3,true));
    d.deliver=true;md_drain(&s,&d,3,317);
    assert(samples==258 && fault_frames==2 && idle());
    printf("R10_SESSION_MD_PASS raw_states=256 accepted_samples=%u reports=%u parsed_faults=%u map_index=0 report_id=1 value_bytes=2 neutral=0008 duplicate_timeout_sink_fail=PASS\n",
        samples,d.calls,fault_frames);
}
