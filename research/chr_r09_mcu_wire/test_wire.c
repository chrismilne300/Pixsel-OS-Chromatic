/* Exact extracted stock parser + CRC; separate fixture-only reply guard.
 * No MCU task, dispatch, driver, RF, GPIO, serial or device. */
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "crc8_sae_j1850.h"
static unsigned errors,proto_v1,proto_v2;
#define ESP_LOGE(tag, ...) do { (void)(tag); errors++; } while(0)
static void FPGA_SetProtoV1(bool v1) { if(v1) proto_v1++; else proto_v2++; }
#include "parser.inc"

typedef enum { OTHER, VALID, FAULT } Result;
typedef struct { bool pending, fault; uint64_t token; uint16_t raw; } Gate;
/* Only receives reconstructed messages from parser; no real transport proof.
 * R06 gameplay bit gate retained. All session/deadline/receiver proof gates
 * external. No route into actual stock ProcessMessage or OSD. */
static Result guard(Gate *g,const RxMsg_t *m) {
    if(m->Addr!=0x0a) return OTHER;
    uint64_t token=0;
    if(m->Header==0x8f && m->Len==10 && g->pending && !g->fault) {
        for(unsigned i=0;i<8;i++) token=(token<<8)|m->Payload[i];
        uint16_t raw=(uint16_t)((m->Payload[8]<<8)|m->Payload[9]);
        if(token && token==g->token && (raw&0xff00)==0x0200) {
            g->pending=false;g->raw=raw;return VALID;
        }
    }
    g->pending=false;g->fault=true;g->raw=0;return FAULT;
}
static unsigned feed(const uint8_t *b,size_t len,RxMsg_t *m) {
    unsigned accepted=0;
    for(size_t i=0;i<len;i++) if(ProcessByte(b[i],m)) accepted++;
    return accepted;
}
static size_t frame(uint8_t *b,uint8_t addr,uint8_t len,uint64_t ticket,uint16_t raw) {
    memset(b,0,16);
    b[0]=0x8f;b[1]=addr;b[2]=len;
    for(unsigned i=0;i<8;i++) b[3+i]=(uint8_t)(ticket>>(56-8*i));
    b[11]=(uint8_t)(raw>>8);b[12]=(uint8_t)raw;
    return crc8_sae_j1850_encode(b,3+len,b);
}
int main(void) {
    uint8_t b[16];
    RxMsg_t m={0};
    unsigned valid=0,reject=0,other=0;
    const uint64_t token=UINT64_C(0x018f8a123456789a);
    /* 8F/8A inside payload must not affect v2 parsing. 256 states. */
    for(unsigned mask=0;mask<256;mask++) {
        size_t n=frame(b,0x0a,10,token+mask,(uint16_t)(0x200|mask));
        assert(n==14 && feed(b,n,&m)==1);
        Gate g={.pending=true,.token=token+mask};
        assert(m.Header==0x8f && m.Len==10 && guard(&g,&m)==VALID);
        assert(g.raw==(0x200|mask) && !g.pending && !g.fault);valid++;
        assert(guard(&g,&m)==FAULT && g.fault && !g.pending && !g.raw);reject++;
    }
    size_t n=frame(b,0x0a,10,token,0x0200);
    for(size_t i=3;i<n;i++) {
        // Every individual payload/CRC bit corruption, not arbitrary framing.
        for(unsigned bit=0;bit<8;bit++) {
            b[i]^=(uint8_t)(1u<<bit);
            assert(feed(b,n,&m)==0);reject++;
            b[i]^=(uint8_t)(1u<<bit);
        }
    }
    const uint16_t bad[]={0,0x0300,0x0400,0x8200,0x0100};
    for(unsigned i=0;i<sizeof(bad)/sizeof(bad[0]);i++) {
        n=frame(b,0x0a,10,token,bad[i]);assert(feed(b,n,&m)==1);
        Gate g={.pending=true,.token=token};assert(guard(&g,&m)==FAULT);reject++;
    }
    n=frame(b,0x0a,10,token,0x0200);assert(feed(b,n,&m)==1);
    Gate wrong={.pending=true,.token=token+1};
    assert(guard(&wrong,&m)==FAULT);reject++;
    Gate absent={.token=token};assert(guard(&absent,&m)==FAULT);reject++;
    n=frame(b,0x0a,10,0,0x0200);assert(feed(b,n,&m)==1);
    Gate zero={.pending=true,.token=0};assert(guard(&zero,&m)==FAULT);reject++;
    n=frame(b,0x0a,10,token,0x0200);assert(feed(b,n,&m)==1);
    Gate faulted={.pending=true,.fault=true,.token=token};
    assert(guard(&faulted,&m)==FAULT);reject++;
    for(unsigned len=1;len<10;len++) {
        n=frame(b,0x0a,(uint8_t)len,token,0x0200);assert(feed(b,n,&m)==1);
        Gate g={.pending=true,.token=token};assert(guard(&g,&m)==FAULT);reject++;
    }
    /* Stock len-zero consumes a dummy byte and may reconstruct. */
    b[0]=0x8f;b[1]=0x0a;b[2]=0;b[3]=0x12;
    n=crc8_sae_j1850_encode(b,4,b);
    assert(n==5 && feed(b,n,&m)==1 && m.Len==0);
    Gate z={.pending=true,.token=token};assert(guard(&z,&m)==FAULT);reject++;
    puts("R09_STOCK_MCU_ZERO_COUNT_WITNESS stock_parser_reconstructs=1 dedicated_guard_rejects=1");
    uint8_t invalid[]={0x8f,0x0a,11};
    assert(feed(invalid,sizeof invalid,&m)==0);reject++;
    n=frame(b,2,2,token,0x0200);assert(feed(b,n,&m)==1);
    Gate g={.pending=true,.token=token};
    assert(guard(&g,&m)==OTHER && g.pending && !g.fault);other++;
    uint8_t legacy[]={0x8a,2,1,2};
    assert(feed(legacy,sizeof legacy,&m)==1 && m.Header==0x8a);
    assert(guard(&g,&m)==OTHER && g.pending);other++;
    n=frame(b,0x8a,10,token,0x0200);assert(feed(b,n,&m)==1);
    assert(guard(&g,&m)==OTHER && g.pending);other++;
    uint8_t legacy_new[]={0x8a,0x0a,1,2};
    assert(feed(legacy_new,sizeof legacy_new,&m)==1);
    assert(guard(&g,&m)==FAULT);reject++;
    printf("R09_MCU_WIRE_HOST_PASS valid=%u rejected=%u other_nonmatching=%u parser_errors=%u v1_markers=%u v2_markers=%u\n",
           valid,reject,other,errors,proto_v1,proto_v2);
}
