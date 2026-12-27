#include "session.h"
#include "crc8_sae_j1850.h"
static void invalidate(chr_r10_session *s) {
    s->lease=false;s->mapped=false;s->mapped_token=0;
    s->mapped_epoch=0;s->mapped_ticket=0;
}
static void sync_state(chr_r10_session *s) {
    if(s->receiver.sup.state==CHR_SUP_DRAIN || s->receiver.sup.state==CHR_SUP_LOST)
        invalidate(s);
}
void chr_r10_stop(chr_r10_session *s) {
    if(s){invalidate(s);chr_r09_stop(&s->receiver);}
}
void chr_r10_transport_reset(chr_r10_session *s){chr_r10_stop(s);}
void chr_r10_send_failed(chr_r10_session *s){chr_r10_stop(s);}
void chr_r10_malformed(chr_r10_session *s){chr_r10_stop(s);}
void chr_r10_peer_lost(chr_r10_session *s) {
    if(s){invalidate(s);chr_r09_lost(&s->receiver);}
}
bool chr_r10_negotiate(chr_r10_session *s,const chr_r10_qualification *q) {
    if(!s || s->receiver.sup.state!=CHR_SUP_OFF || s->mapped) return false;
    s->lease=false;
    /* Version/identity must come from an independent observation; no 0A
       command for negotiation currently exists. Never infer from MCU labels. */
    if(!q || q->version!=CHR_R10_VERSION || q->header!=0x8f ||
       q->addr!=CHR_R10_ADDR || q->request_len!=CHR_R10_REQ_LEN ||
       q->reply_len!=CHR_R10_REPLY_LEN || !q->independently_observed ||
       !q->transport_drained || !q->parser_idle || !q->continuity ||
       q->high_water<s->token_last || q->high_water==UINT64_MAX) return false;
    s->token_last=q->high_water;s->lease=true;return true;
}
bool chr_r10_arm(chr_r10_session *s,uint64_t epoch,unsigned proofs,uint64_t ms) {
    if(!s || !s->lease || s->mapped) return false;
    s->lease=false; /* one shot, including failed arm */
    return chr_r09_arm(&s->receiver,epoch,proofs,ms);
}
bool chr_r10_tick(chr_r10_session *s,uint64_t ms,chr_tx_sink sink,void *ctx) {
    if(!s)return false;
    bool ok=chr_r09_tick(&s->receiver,ms,sink,ctx);
    sync_state(s);return ok;
}
bool chr_r10_peer_ready(chr_r10_session *s,uint64_t epoch,bool independently_verified) {
    return s && chr_r09_peer_observed_ready(&s->receiver,epoch,independently_verified);
}
size_t chr_r10_poll(chr_r10_session *s,uint64_t ms,uint8_t *out,size_t cap) {
    if(!s || !out || cap<CHR_R10_REQ_FRAME || s->receiver.sup.state!=CHR_SUP_ACTIVE) return 0;
    if(s->token_last==UINT64_MAX && !s->mapped){chr_r10_stop(s);return 0;}
    uint64_t ticket;
    /* Let prior receiver/supervisor observe time even during double poll. */
    if(!chr_r09_poll(&s->receiver,ms,&ticket)){sync_state(s);return 0;}
    if(s->mapped || s->token_last==UINT64_MAX){chr_r10_stop(s);return 0;}
    s->mapped=true;s->mapped_token=++s->token_last;
    s->mapped_epoch=s->receiver.sup.epoch;s->mapped_ticket=ticket;
    out[0]=0x8f;out[1]=CHR_R10_ADDR;out[2]=CHR_R10_REQ_LEN;
    for(unsigned i=0;i<8;i++)out[3+i]=(uint8_t)(s->mapped_token>>(56-8*i));
    size_t n=crc8_sae_j1850_encode(out,11,out);
    if(n!=CHR_R10_REQ_FRAME){chr_r10_send_failed(s);return 0;}
    return n;
}
chr_r10_dispatch chr_r10_on_parsed(chr_r10_session *s,uint8_t header,uint8_t addr,
                                  uint8_t len,const uint8_t *payload,uint64_t ms) {
    /* Exact address demultiplex, no masking. Pass all unrelated reconstructed
       messages untouched through the caller's existing native path. */
    if(addr!=CHR_R10_ADDR)return CHR_R10_NATIVE;
    if(!s)return CHR_R10_FAULT;
    if(header==0x8f && len==CHR_R10_REPLY_LEN && payload && s->mapped &&
       s->receiver.sup.state==CHR_SUP_ACTIVE) {
        uint64_t token=0;
        for(unsigned i=0;i<8;i++)token=(token<<8)|payload[i];
        uint16_t raw=(uint16_t)(((uint16_t)payload[8]<<8)|payload[9]);
        if(token && token==s->mapped_token && (raw&0xff00)==0x0200 &&
           chr_r09_reply(&s->receiver,s->mapped_epoch,s->mapped_ticket,raw,true,ms)){
            s->mapped=false;s->mapped_token=0;s->mapped_epoch=0;s->mapped_ticket=0;
            return CHR_R10_SAMPLE;
        }
    }
    chr_r10_stop(s);return CHR_R10_FAULT;
}
bool chr_r10_remote_neutral(chr_r10_session *s,uint64_t epoch,bool independently_verified) {
    return s && chr_r09_remote_neutral(&s->receiver,epoch,independently_verified);
}
