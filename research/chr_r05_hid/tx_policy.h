#ifndef CHR_R05_TX_POLICY_H
#define CHR_R05_TX_POLICY_H
#include "pad.h"
/* Single-owner, transport-independent. ready flags must be externally verified
 * for the SAME peer/session. This module does not authenticate or subscribe. */
typedef bool (*chr_tx_sink)(void *, chr_pad_report);
typedef struct {
    chr_pad_session pad;
    uint64_t epoch;
    bool ready, neutral_accepted;
} chr_tx_policy;
void chr_tx_session(chr_tx_policy *s, uint64_t epoch, bool connected,
                    bool authorized, bool subscribed);
bool chr_tx_sample(chr_tx_policy *s, uint16_t raw, uint64_t ms);
bool chr_tx_tick(chr_tx_policy *s, uint64_t ms, chr_tx_sink sink, void *ctx);
#endif
