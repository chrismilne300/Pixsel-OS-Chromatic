#include "supervisor.h"
#include <stdint.h>
static void clear_pending(chr_supervisor *s) {
    s->pending=false;s->ticket=0;s->deadline=0;
}
void chr_sup_stop(chr_supervisor *s) {
    if(s->state!=CHR_SUP_ACTIVE) return;
    clear_pending(s);
    s->local_neutral=false;
    /* Clear stale held state without revoking the live sink for drain. */
    chr_tx_session(&s->tx,s->epoch,false,false,false);
    chr_tx_session(&s->tx,s->epoch,true,true,true);
    s->state=CHR_SUP_DRAIN;
}
void chr_sup_link_lost(chr_supervisor *s) {
    if(s->state==CHR_SUP_OFF) return;
    clear_pending(s);
    s->local_neutral=false;
    chr_tx_session(&s->tx,s->epoch,false,false,false);
    s->state=CHR_SUP_LOST;
}
static bool time_ok(chr_supervisor *s,uint64_t ms) {
    if(s->clock_valid && ms<s->last_ms) {
        chr_sup_stop(s);
        return false;
    }
    s->last_ms=ms;s->clock_valid=true;
    if(s->state==CHR_SUP_ACTIVE && s->pending && ms>s->deadline) {
        chr_sup_stop(s);return false;
    }
    return true;
}
bool chr_sup_arm(chr_supervisor *s,uint64_t epoch,unsigned proofs,uint64_t ms) {
    if(s->state!=CHR_SUP_OFF || proofs!=CHR_PROOF_ALL ||
       !epoch || epoch<=s->epoch || !time_ok(s,ms)) return false;
    s->epoch=epoch;s->serial=0;s->local_neutral=false;
    clear_pending(s);
    chr_tx_session(&s->tx,epoch,true,true,true);
    s->state=CHR_SUP_ACTIVE;
    return true;
}
bool chr_sup_poll(chr_supervisor *s,uint64_t ms,uint64_t *ticket) {
    if(!time_ok(s,ms) || s->state!=CHR_SUP_ACTIVE || !ticket ||
       !s->tx.neutral_accepted || s->pending) return false;
    if(s->serial==UINT64_MAX || ms>UINT64_MAX-CHR_MODEL_DEADLINE_MS) {
        chr_sup_stop(s);return false;
    }
    s->ticket=++s->serial;s->pending=true;
    s->deadline=ms+CHR_MODEL_DEADLINE_MS;
    *ticket=s->ticket;return true;
}
bool chr_sup_reply(chr_supervisor *s,uint64_t epoch,uint64_t ticket,uint16_t raw,
                   bool validated_atomic_frame,uint64_t ms) {
    if(!time_ok(s,ms) || s->state!=CHR_SUP_ACTIVE) return false;
    if(!s->pending || epoch!=s->epoch || ticket!=s->ticket ||
       !validated_atomic_frame || raw>0x3ffu || (raw&0x300u)!=0x200u) {
        chr_sup_stop(s);return false;
    }
    clear_pending(s);
    if(!chr_tx_sample(&s->tx,raw,ms)) {
        chr_sup_stop(s);return false;
    }
    return true;
}
bool chr_sup_tick(chr_supervisor *s,uint64_t ms,chr_tx_sink sink,void *ctx) {
    bool time_valid=time_ok(s,ms);
    if(s->state!=CHR_SUP_ACTIVE && s->state!=CHR_SUP_DRAIN) return false;
    /* Drain even on a regressing clock; no active report can survive stop. */
    if(!time_valid && s->state==CHR_SUP_ACTIVE) return false;
    bool ok=chr_tx_tick(&s->tx,ms,sink,ctx);
    if(s->state==CHR_SUP_ACTIVE && !ok) chr_sup_stop(s);
    else if(s->state==CHR_SUP_DRAIN) s->local_neutral=ok;
    return ok;
}
bool chr_sup_neutral_confirmed(chr_supervisor *s,uint64_t epoch,bool independently_verified) {
    if(epoch!=s->epoch || !independently_verified) return false;
    if(s->state==CHR_SUP_DRAIN && !s->local_neutral) return false;
    if(s->state!=CHR_SUP_DRAIN && s->state!=CHR_SUP_LOST) return false;
    /* LOST requires externally proven remote fail-neutral; not a disconnect alone. */
    chr_tx_session(&s->tx,s->epoch,false,false,false);
    clear_pending(s);s->local_neutral=false;s->state=CHR_SUP_OFF;return true;
}
bool chr_sup_release_ok(const chr_supervisor *s) {return s->state==CHR_SUP_OFF;}
