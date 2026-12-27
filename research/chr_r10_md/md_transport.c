#include "md_transport.h"
#include "md_hat.h"
_Static_assert((int)CHR_PAD_REPORT_ID==(int)CHR_MD_REPORT_ID,"unchanged report ID");
_Static_assert(sizeof(chr_r09b_hat_report)==CHR_MD_VALUE_BYTES,"exact value length");

bool chr_md_send_normalized(chr_md_sink sink,void *ctx,chr_pad_report r) {
    if(!sink) return false;
    chr_r09b_hat_report hat;
    bool valid=chr_r09b_hat_from_pad(r,&hat);
    /* Invalid normalized input produces 00 08; attempt only neutral, yet
     * report failure even if the sink accepted it. Remote state unknown. */
    bool accepted=sink(ctx,CHR_MD_MAP_INDEX,CHR_MD_REPORT_ID,hat.bytes,sizeof(hat.bytes));
    return valid && accepted;
}

struct context { chr_md_sink sink; void *ctx; };
static bool encode(void *ctx,chr_pad_report r) {
    struct context *c=ctx;
    return chr_md_send_normalized(c->sink,c->ctx,r);
}
bool chr_md_tick(chr_r09_receiver_gate *s,uint64_t ms,chr_md_sink sink,void *ctx) {
    struct context c={sink,ctx};
    /* Existing supervisor controls all prime / active / stale / drain
     * reports; a single adapter converts the exact normalized R04 report. */
    return chr_r09_tick(s,ms,encode,&c);
}
