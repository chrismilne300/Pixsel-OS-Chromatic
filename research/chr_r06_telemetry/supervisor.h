#ifndef CHR_R06_SUPERVISOR_H
#define CHR_R06_SUPERVISOR_H
#include "tx_policy.h"
/* Offline policy model only. No serial, GPIO, radio, task, or sleep APIs.
 * Proof bits are external prerequisites, NOT facts established by this code.
 * The stock request/reply path is not qualified for correlated atomic samples.
 */
typedef enum { CHR_SUP_OFF, CHR_SUP_ACTIVE, CHR_SUP_DRAIN, CHR_SUP_LOST } chr_sup_state;
enum {
    CHR_PROOF_OPT_IN=1, CHR_PROOF_PEER=2, CHR_PROOF_ROUTE=4,
    CHR_PROOF_ATOMIC=8, CHR_PROOF_POWER=16, CHR_PROOF_ALL=31,
    CHR_MODEL_DEADLINE_MS=30 /* hypothetical; not a measured stock latency */
};
typedef struct {
    chr_tx_policy tx;
    chr_sup_state state;
    uint64_t epoch, last_ms, serial, ticket, deadline;
    bool pending, local_neutral, clock_valid;
} chr_supervisor;
/* Zero-initialized supervisor. All proof bits required; epoch never reused. */
bool chr_sup_arm(chr_supervisor *s,uint64_t epoch,unsigned proofs,uint64_t ms);
bool chr_sup_poll(chr_supervisor *s,uint64_t ms,uint64_t *ticket);
bool chr_sup_reply(chr_supervisor *s,uint64_t epoch,uint64_t ticket,uint16_t raw,
                   bool validated_atomic_frame,uint64_t ms);
bool chr_sup_tick(chr_supervisor *s,uint64_t ms,chr_tx_sink sink,void *ctx);
void chr_sup_stop(chr_supervisor *s); /* voluntary end, menu, sleep pending */
void chr_sup_link_lost(chr_supervisor *s); /* never imply remote neutral */
bool chr_sup_neutral_confirmed(chr_supervisor *s,uint64_t epoch,bool independently_verified);
bool chr_sup_release_ok(const chr_supervisor *s);
#endif
