/* Exact stock byte parser + CRC, with observation only; stock application
 * dispatcher, FreeRTOS/UART and RF deliberately absent. */
#include <assert.h>
#include <string.h>
#include <stdio.h>
#include "session.h"
#include "crc8_sae_j1850.h"
static unsigned errors,v1,v2,native,samples,fault_frames,malformed;
#define ESP_LOGE(tag,...) do { (void)(tag); ++errors; } while(0)
static void FPGA_SetProtoV1(bool yes){if(yes)++v1;else ++v2;}
#include "parser.inc"

typedef struct { bool deliver; unsigned reports; chr_pad_report last; } sink_state;
static bool sink(void *p,chr_pad_report report){
    sink_state *d=p;if(!d->deliver)return false;
    d->reports++;d->last=report;return true;
}
static bool neutral(const sink_state *d){
    return d->last.bytes[0]==0 && d->last.bytes[1]==0 && d->last.bytes[2]==0;
}
static bool idle(void){return _eState==kScanForHeaderMarker && BufferIndex==0;}
/* Observation of actual parser pre-state only. The stock parser still
 * consumes every byte, including invalid lengths. Production callback not
 * implemented. Malformed dedicated CRC/length faults immediately. */
static void feed(chr_r10_session *s,const uint8_t *b,size_t len,uint64_t ms){
    for(size_t i=0;i<len;i++){
        RxState_t pre=_eState;
        bool dedicated=(pre==kWaitForV2Len||pre==kWaitForV2Payload||pre==kWaitForV2CRC)
                       && DecodeBuffer[1]==CHR_R10_ADDR;
        RxMsg_t m={0};
        bool reconstructed=ProcessByte(b[i],&m);
        if(reconstructed){
            RxMsg_t original=m;
            chr_r10_dispatch d=chr_r10_on_parsed(s,m.Header,m.Addr,m.Len,m.Payload,ms);
            assert(memcmp(&original,&m,sizeof(m))==0);
            if(d==CHR_R10_NATIVE){assert(m.Addr!=CHR_R10_ADDR);native++;}
            else if(d==CHR_R10_SAMPLE)samples++;
            else fault_frames++;
        } else if(dedicated && ((pre==kWaitForV2Len && b[i]!=CHR_R10_REPLY_LEN)
                               || pre==kWaitForV2CRC)){
            chr_r10_malformed(s);malformed++;
        }
    }
}
static size_t frame(uint8_t *b,uint8_t addr,uint8_t len,uint64_t token,uint16_t raw){
    memset(b,0,16);b[0]=0x8f;b[1]=addr;b[2]=len;
    for(unsigned i=0;i<8;i++)b[3+i]=(uint8_t)(token>>(56-8*i));
    b[11]=(uint8_t)(raw>>8);b[12]=(uint8_t)raw;
    return crc8_sae_j1850_encode(b,3+len,b);
}
static uint64_t request(chr_r10_session *s,uint64_t ms){
    uint8_t b[CHR_R10_REQ_FRAME],sentinel[CHR_R10_REQ_FRAME];
    memset(b,0x55,sizeof(b));memcpy(sentinel,b,sizeof(b));
    assert(chr_r10_poll(s,ms,b,sizeof(b)-1)==0 && !memcmp(b,sentinel,sizeof(b)));
    assert(chr_r10_poll(s,ms,b,sizeof(b))==sizeof(b));
    assert(crc8_sae_j1850_decode(b,sizeof(b)) && b[0]==0x8f && b[1]==0x0a && b[2]==8);
    uint64_t t=0;for(unsigned i=0;i<8;i++)t=(t<<8)|b[3+i];
    assert(t && t==s->mapped_token && t==s->token_last);
    memcpy(sentinel,b,sizeof(b));assert(chr_r10_poll(s,ms,b,sizeof(b))==0);
    assert(!memcmp(sentinel,b,sizeof(b)) && s->mapped_token==t);
    return t;
}
static chr_r10_qualification qualification(uint64_t floor){
    return (chr_r10_qualification){1,0x8f,0x0a,8,10,true,true,idle(),true,floor};
}
static void start(chr_r10_session *s,sink_state *d,uint64_t epoch,uint64_t now,uint64_t floor){
    chr_r10_qualification q=qualification(floor);
    assert(chr_r10_negotiate(s,&q));assert(chr_r10_arm(s,epoch,CHR_PROOF_ALL,now));
    uint8_t b[12];
    for(unsigned i=0;i<3;i++){
        assert(chr_r10_poll(s,now+i,b,sizeof(b))==0);
        assert(chr_r10_tick(s,now+i,sink,d) && neutral(d));
    }
    assert(!chr_r10_peer_ready(s,epoch+1,true));
    assert(!chr_r10_peer_ready(s,epoch,false));
    assert(chr_r10_poll(s,now+2,b,sizeof(b))==0);
    /* Fixture independent receiver-ready witness, not BLE acknowledgment. */
    assert(chr_r10_peer_ready(s,epoch,true));
    assert(!chr_r10_peer_ready(s,epoch,true));
}
static void drain(chr_r10_session *s,sink_state *d,uint64_t epoch,uint64_t ms){
    assert(s->receiver.sup.state==CHR_SUP_DRAIN && !s->mapped);
    assert(!chr_r10_remote_neutral(s,epoch,true)); /* no local neutral submitted */
    assert(!chr_r10_remote_neutral(s,epoch+1,true));
    assert(chr_r10_tick(s,ms,sink,d) && neutral(d));
    assert(!chr_r10_remote_neutral(s,epoch,false));
    assert(chr_r10_remote_neutral(s,epoch,true)); /* fixture independent proof */
    assert(chr_sup_release_ok(&s->receiver.sup));
}
static void negotiation_tests(void){
    chr_r10_session s={0};chr_r10_qualification q=qualification(0);
    assert(!chr_r10_arm(&s,1,CHR_PROOF_ALL,0));
    assert(!chr_r10_negotiate(&s,NULL));
    q.version=2;assert(!chr_r10_negotiate(&s,&q));q.version=1;
    q.header=0x8a;assert(!chr_r10_negotiate(&s,&q));q.header=0x8f;
    q.addr=0x8a;assert(!chr_r10_negotiate(&s,&q));q.addr=0x0a;
    q.request_len=7;assert(!chr_r10_negotiate(&s,&q));q.request_len=8;
    q.reply_len=9;assert(!chr_r10_negotiate(&s,&q));q.reply_len=10;
    q.independently_observed=false;assert(!chr_r10_negotiate(&s,&q));q.independently_observed=true;
    q.transport_drained=false;assert(!chr_r10_negotiate(&s,&q));q.transport_drained=true;
    q.parser_idle=false;assert(!chr_r10_negotiate(&s,&q));q.parser_idle=true;
    q.continuity=false;assert(!chr_r10_negotiate(&s,&q));q.continuity=true;
    q.high_water=UINT64_MAX;assert(!chr_r10_negotiate(&s,&q));q.high_water=0;
    assert(chr_r10_negotiate(&s,&q));
    assert(!chr_r10_arm(&s,1,CHR_PROOF_ALL&~CHR_PROOF_ROUTE,0));
    assert(!chr_r10_arm(&s,1,CHR_PROOF_ALL,0)); /* one-shot lease consumed */
}
static void sample_matrix(void){
    chr_r10_session s={0};sink_state d={.deliver=true};
    const uint64_t epoch=UINT64_C(0x1122334455667788);
    const uint64_t floor=UINT64_C(0x018f8a1234567800);
    start(&s,&d,epoch,0,floor);
    unsigned n0=native,s0=samples;
    for(unsigned raw=0;raw<256;raw++){
        uint64_t ms=10+raw,t=request(&s,ms);
        assert(t==floor+raw+1 && s.mapped_epoch==epoch && s.mapped_ticket==raw+1);
        /* Exact stock legacy v1 native, v2 native and raw 8A alias traffic.
           They must leave pending correlation and freshness unchanged. */
        uint8_t legacy[]={0x8a,2,1,2},b[16];
        feed(&s,legacy,sizeof(legacy),ms);
        size_t n=frame(b,2,2,t,0x0200);feed(&s,b,n,ms);
        n=frame(b,0x8a,10,t,0x0200);feed(&s,b,n,ms);
        assert(s.mapped && s.mapped_token==t && s.receiver.sup.pending);
        n=frame(b,0x0a,10,t,(uint16_t)(0x200|raw));
        feed(&s,b,5,ms);assert(s.mapped && !idle());
        feed(&s,b+5,n-5,ms);assert(!s.mapped && idle());
        assert(chr_r10_tick(&s,ms,sink,&d));
        uint8_t buttons=(uint8_t)(((raw>>3)&1u)|(((raw>>2)&1u)<<1)|
            (((raw>>1)&1u)<<2)|((raw&1u)<<3));
        unsigned right=(raw>>5)&1u,left=(raw>>6)&1u,down=(raw>>7)&1u,up=(raw>>4)&1u;
        assert(d.last.bytes[0]==buttons &&
               d.last.bytes[1]==(right==left?0:(right?0x7f:0x81)) &&
               d.last.bytes[2]==(down==up?0:(down?0x7f:0x81)));
    }
    assert(samples-s0==256 && native-n0==768);
    chr_r10_stop(&s);drain(&s,&d,epoch,266);
    chr_r10_qualification q=qualification(s.token_last-1);
    assert(!chr_r10_negotiate(&s,&q)); /* never roll back reused lifetime */
    start(&s,&d,epoch+1,270,s.token_last);
    uint64_t t=request(&s,274);assert(t==floor+257 && s.mapped_ticket==1);
    uint8_t b[16];size_t n=frame(b,0x0a,10,t-1,0x200);
    feed(&s,b,n,274);drain(&s,&d,epoch+1,275);
    puts("R10_SESSION_MATRIX_PASS 256 held/input cases; 768 native v1/v2/alias frames; epoch mapped without truncation; stale prior token rejected");
}
static void fault_matrix(void){
    /* Independent fixture sessions; no wire token reuse in a live object. */
    for(unsigned f=0;f<12;f++){
        chr_r10_session s={0};sink_state d={.deliver=true};
        start(&s,&d,1,100,0);
        uint64_t t=request(&s,104);uint8_t b[16];
        size_t n=frame(b,0x0a,10,t,0x20c);
        switch(f){
        case 0: /* malformed dedicated CRC */
            b[13]^=1u;feed(&s,b,n,104);break;
        case 1: /* bounded native parser accepts zero with dummy data, guard refuses */
            b[0]=0x8f;b[1]=0x0a;b[2]=0;b[3]=0x44;
            n=crc8_sae_j1850_encode(b,4,b);feed(&s,b,n,104);break;
        case 2: /* oversized dedicated */
            b[2]=11;feed(&s,b,3,104);break;
        case 3: /* short CRC-valid dedicated */
            n=frame(b,0x0a,9,t,0x20c);feed(&s,b,n,104);break;
        case 4: /* wrong token */
            n=frame(b,0x0a,10,t+1,0x20c);feed(&s,b,n,104);break;
        case 5: /* duplicate after valid held input */
            feed(&s,b,n,104);assert(chr_r10_tick(&s,104,sink,&d)&&!neutral(&d));
            feed(&s,b,n,105);break;
        case 6: /* open menu status */
            n=frame(b,0x0a,10,t,0x000c);feed(&s,b,n,104);break;
        case 7: /* v1 alias to new operation: not v2 */
            {uint8_t v[]={0x8a,0x0a,1,2};feed(&s,v,sizeof(v),104);}break;
        case 8: /* one tick past model deadline */
            feed(&s,b,n,135);break;
        case 9: /* send failure leaves token consumed */
            chr_r10_send_failed(&s);break;
        case 10: /* reset interlock */
            chr_r10_transport_reset(&s);break;
        case 11: /* active sink failure */
            d.deliver=false;assert(!chr_r10_tick(&s,105,sink,&d));d.deliver=true;break;
        }
        assert(s.token_last==t && !s.mapped && !s.lease && idle());
        drain(&s,&d,1,136);
        assert(!chr_r10_arm(&s,2,CHR_PROOF_ALL,137));
        chr_r10_qualification q=qualification(t-1);
        assert(!chr_r10_negotiate(&s,&q));
        start(&s,&d,2,140,t);
        uint64_t next=request(&s,144);assert(next==t+1);
        n=frame(b,0x0a,10,next,0x200);feed(&s,b,n,144);
        assert(chr_r10_tick(&s,144,sink,&d)&&neutral(&d));
        chr_r10_stop(&s);drain(&s,&d,2,145);
    }
    puts("R10_SESSION_FAULT_MATRIX_PASS 12 categories; fresh independent lease, epoch and monotonic token required after each");
}
static void partial_timeout_and_loss(void){
    chr_r10_session s={0};sink_state d={.deliver=true};
    start(&s,&d,1,0,0);
    uint64_t t=request(&s,4);uint8_t b[16];size_t n=frame(b,0x0a,10,t,0x20c);
    feed(&s,b,5,4);assert(!idle() && s.mapped);
    assert(chr_r10_tick(&s,35,sink,&d) && neutral(&d));
    assert(s.receiver.sup.state==CHR_SUP_DRAIN && !s.mapped && !idle());
    assert(chr_r10_remote_neutral(&s,1,true));
    chr_r10_qualification q=qualification(t);
    assert(!q.parser_idle && !chr_r10_negotiate(&s,&q));
    unsigned f0=fault_frames,s0=samples;
    feed(&s,b+5,n-5,36);assert(idle() && fault_frames==f0+1 && samples==s0);
    q=qualification(t);assert(chr_r10_negotiate(&s,&q));
    feed(&s,b,n,37); /* unsolicited while OFF revokes just-granted lease */
    assert(!s.lease && !chr_r10_arm(&s,2,CHR_PROOF_ALL,38));
    start(&s,&d,2,40,t);
    uint64_t next=request(&s,44);
    n=frame(b,0x0a,10,next,0x20c);
    // Deadline exactly inclusive and native CRC failure does not select route.
    uint8_t native_bad[16];size_t nn=frame(native_bad,2,2,0,0);
    native_bad[nn-1]^=1;feed(&s,native_bad,nn,45);
    assert(s.mapped && s.receiver.sup.state==CHR_SUP_ACTIVE && idle());
    feed(&s,b,n,74);assert(!s.mapped && s.receiver.sup.state==CHR_SUP_ACTIVE);
    assert(chr_r10_tick(&s,74,sink,&d) && !neutral(&d));
    request(&s,75);
    // Regressing clock: old held input cleared, no stale active report.
    assert(chr_r10_tick(&s,74,sink,&d) && neutral(&d));
    assert(!s.mapped && s.receiver.sup.state==CHR_SUP_DRAIN);
    assert(chr_r10_remote_neutral(&s,2,true));
    start(&s,&d,3,76,s.token_last);request(&s,80);
    unsigned sent=d.reports;
    chr_r10_peer_lost(&s);
    assert(s.receiver.sup.state==CHR_SUP_LOST && !s.mapped);
    assert(!chr_r10_tick(&s,81,sink,&d) && d.reports==sent);
    assert(!chr_r10_remote_neutral(&s,3,false) && !chr_r10_remote_neutral(&s,2,true));
    assert(chr_r10_remote_neutral(&s,3,true)); /* independent fixture remote-neutral proof */
    assert(!chr_r10_arm(&s,4,CHR_PROOF_ALL,82));
    puts("R10_SESSION_PARTIAL_PASS partial parser kept intact; timeout drain; stale continuation and stale leased reply rejected; native malformed CRC isolated; deadline inclusive; clock regression and lost-peer gates");
}
static void wrap_test(void){
    chr_r10_session s={0};sink_state d={.deliver=true};
    start(&s,&d,1,0,UINT64_MAX-1);
    uint64_t t=request(&s,4);assert(t==UINT64_MAX);
    uint8_t b[16];size_t n=frame(b,0x0a,10,t,0x200);feed(&s,b,n,4);
    assert(chr_r10_poll(&s,5,b,sizeof(b))==0 && s.token_last==UINT64_MAX);
    drain(&s,&d,1,6);
    chr_r10_qualification q=qualification(t);
    assert(!chr_r10_negotiate(&s,&q));
    puts("R10_SESSION_TOKEN_EXHAUSTION_PASS no wrapping to zero/reuse");
}
int main(void){
    negotiation_tests();sample_matrix();fault_matrix();partial_timeout_and_loss();wrap_test();
    assert(idle());
    printf("R10_SESSION_HOST_PASS samples=%u native=%u fault_frames=%u malformed_observations=%u parser_errors=%u v1=%u v2=%u\n",
        samples,native,fault_frames,malformed,errors,v1,v2);
    return 0;
}
