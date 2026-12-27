#ifndef CHR_R09_RECEIVER_GATE_H
#define CHR_R09_RECEIVER_GATE_H
#include "supervisor.h"

/* Offline proof wrapper. NOT a Bluetooth transport, pairing API or automatic
 * calibration acknowledgment. The count of local submissions is necessary
 * screening only. BlueRetro remote receipt must be independently established. */
enum { CHR_R09_NEUTRAL_PRIME_MIN = 3 };
typedef struct {
    chr_supervisor sup;
    unsigned prime_local;
    bool peer_ready;
} chr_r09_receiver_gate;
bool chr_r09_arm(chr_r09_receiver_gate *, uint64_t, unsigned, uint64_t);
bool chr_r09_tick(chr_r09_receiver_gate *, uint64_t, chr_tx_sink, void *);
bool chr_r09_peer_observed_ready(chr_r09_receiver_gate *, uint64_t, bool);
bool chr_r09_poll(chr_r09_receiver_gate *, uint64_t, uint64_t *);
bool chr_r09_reply(chr_r09_receiver_gate *, uint64_t, uint64_t, uint16_t, bool, uint64_t);
void chr_r09_stop(chr_r09_receiver_gate *);
void chr_r09_lost(chr_r09_receiver_gate *);
bool chr_r09_remote_neutral(chr_r09_receiver_gate *, uint64_t, bool);
#endif
