#ifndef CHR_R10_SESSION_H
#define CHR_R10_SESSION_H
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include "receiver_gate.h"

/* HOST ONLY single owner. No hardware, persistent counter backend, negotiation
 * packets or physical drain proof. Every external bool is a fixture witness. */
enum { CHR_R10_VERSION=1, CHR_R10_ADDR=0x0a, CHR_R10_REQ_LEN=8,
       CHR_R10_REPLY_LEN=10, CHR_R10_REQ_FRAME=12 };
typedef struct {
    uint8_t version, header, addr, request_len, reply_len;
    bool independently_observed, transport_drained, parser_idle, continuity;
    uint64_t high_water;
} chr_r10_qualification;
typedef struct {
    chr_r09_receiver_gate receiver;
    uint64_t token_last, mapped_token, mapped_epoch, mapped_ticket;
    bool lease, mapped;
} chr_r10_session;
typedef enum { CHR_R10_NATIVE, CHR_R10_SAMPLE, CHR_R10_FAULT } chr_r10_dispatch;
bool chr_r10_negotiate(chr_r10_session *,const chr_r10_qualification *);
bool chr_r10_arm(chr_r10_session *,uint64_t,unsigned,uint64_t);
bool chr_r10_tick(chr_r10_session *,uint64_t,chr_tx_sink,void *);
bool chr_r10_peer_ready(chr_r10_session *,uint64_t,bool);
size_t chr_r10_poll(chr_r10_session *,uint64_t,uint8_t *,size_t);
chr_r10_dispatch chr_r10_on_parsed(chr_r10_session *,uint8_t,uint8_t,uint8_t,
                                  const uint8_t *,uint64_t);
/* Called by parser observer when actual malformed dedicated stream is detected.
 * Caller must not fabricate a successful parsed message/CRC. */
void chr_r10_malformed(chr_r10_session *);
void chr_r10_send_failed(chr_r10_session *);
void chr_r10_stop(chr_r10_session *);
void chr_r10_transport_reset(chr_r10_session *);
void chr_r10_peer_lost(chr_r10_session *);
bool chr_r10_remote_neutral(chr_r10_session *,uint64_t,bool);
#endif
