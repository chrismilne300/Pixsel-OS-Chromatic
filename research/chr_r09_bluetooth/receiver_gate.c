#include "receiver_gate.h"

static void revoke(chr_r09_receiver_gate *s) {
    s->peer_ready=false;
    s->prime_local=0;
}
bool chr_r09_arm(chr_r09_receiver_gate *s,uint64_t epoch,unsigned proofs,uint64_t ms) {
    if(!s || !chr_sup_arm(&s->sup,epoch,proofs,ms)) return false;
    revoke(s);
    return true;
}
bool chr_r09_tick(chr_r09_receiver_gate *s,uint64_t ms,chr_tx_sink sink,void *ctx) {
    if(!s) return false;
    bool ok=chr_sup_tick(&s->sup,ms,sink,ctx);
    if(s->sup.state!=CHR_SUP_ACTIVE) revoke(s);
    else if(ok && !s->peer_ready && s->prime_local<CHR_R09_NEUTRAL_PRIME_MIN)
        ++s->prime_local;
    return ok;
}
bool chr_r09_peer_observed_ready(chr_r09_receiver_gate *s,uint64_t epoch,bool independently_verified) {
    if(!s || !independently_verified || s->sup.state!=CHR_SUP_ACTIVE ||
       s->sup.epoch!=epoch || s->prime_local<CHR_R09_NEUTRAL_PRIME_MIN ||
       !s->sup.tx.neutral_accepted || s->sup.pending || s->peer_ready) return false;
    s->peer_ready=true;
    return true;
}
bool chr_r09_poll(chr_r09_receiver_gate *s,uint64_t ms,uint64_t *ticket) {
    if(!s || !s->peer_ready) return false;
    bool ok=chr_sup_poll(&s->sup,ms,ticket);
    if(s->sup.state!=CHR_SUP_ACTIVE) revoke(s);
    return ok;
}
bool chr_r09_reply(chr_r09_receiver_gate *s,uint64_t epoch,uint64_t ticket,uint16_t raw,bool valid,uint64_t ms) {
    if(!s) return false;
    if(!s->peer_ready) {
        chr_r09_stop(s);
        return false;
    }
    bool ok=chr_sup_reply(&s->sup,epoch,ticket,raw,valid,ms);
    if(s->sup.state!=CHR_SUP_ACTIVE) revoke(s);
    return ok;
}
void chr_r09_stop(chr_r09_receiver_gate *s) {
    if(s) {chr_sup_stop(&s->sup);revoke(s);}
}
void chr_r09_lost(chr_r09_receiver_gate *s) {
    if(s) {chr_sup_link_lost(&s->sup);revoke(s);}
}
bool chr_r09_remote_neutral(chr_r09_receiver_gate *s,uint64_t epoch,bool independently_verified) {
    if(!s || !chr_sup_neutral_confirmed(&s->sup,epoch,independently_verified)) return false;
    revoke(s);return true;
}
