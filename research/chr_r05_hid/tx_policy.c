#include "tx_policy.h"
void chr_tx_session(chr_tx_policy *s, uint64_t epoch, bool connected,
                    bool authorized, bool subscribed) {
    bool ready=epoch!=0 && connected && authorized && subscribed;
    if (s->epoch!=epoch || s->ready!=ready || !ready) {
        chr_pad_set_session(&s->pad,false,false);
        s->neutral_accepted=false;
    }
    s->epoch=epoch;
    s->ready=ready;
    chr_pad_set_session(&s->pad,ready,ready);
}
bool chr_tx_sample(chr_tx_policy *s, uint16_t raw, uint64_t ms) {
    if (!s->ready || !s->neutral_accepted) return false;
    return chr_pad_sample(&s->pad,raw,ms);
}
bool chr_tx_tick(chr_tx_policy *s, uint64_t ms, chr_tx_sink sink, void *ctx) {
    if (!s->ready || !sink) return false;
    chr_pad_report report={{0,0,0}};
    if(s->neutral_accepted) report=chr_pad_current(&s->pad,ms);
    if (!sink(ctx,report)) {
        s->neutral_accepted=false;
        chr_pad_set_session(&s->pad,false,false);
        chr_pad_set_session(&s->pad,true,true);
        return false;
    }
    s->neutral_accepted=true;
    return true;
}
