#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "adapter/adapter.h"
#include "adapter/hid_parser.h"
#include "adapter/wireless/hid_generic.h"
#include "receiver_gate.h"
#include "lab18n_map.h"
#include "candidate_map.h"

/* Only the exact upstream bridge function's referenced bt_dev field is needed.
 * Host abstraction: no hardware/host radio, no OS, no physical data. */
struct bt_dev { struct bt_ids ids; };
struct bt_adapter bt_adapter={0};
struct wired_adapter wired_adapter={0};
static struct bt_dev peer;
static struct raw_src_mapping maps[REPORT_MAX];
static struct wireless_ctrl observed;
static unsigned consumed;
static _Alignas(4) uint8_t input[8];

/* Stop at actual HID-to-generic mapper. Do NOT imply wired output mapping. */
void adapter_bridge(struct bt_data *d) {
    assert(d->base.input_len==3);
    assert(hid_to_generic(d,&observed)==0);
    ++consumed;
}
#include "upstream_bridge_fragment.h"

#define B(x) (1u<<(x))
static void setup(uint8_t *desc,size_t size) {
    hid_parser_free_reports(0);
    memset(&peer,0,sizeof(peer));
    memset(&bt_adapter,0,sizeof(bt_adapter));
    memset(maps,0,sizeof(maps));
    memset(&observed,0,sizeof(observed));
    memset(input,0,sizeof(input));
    consumed=0;
    peer.ids.id=0;
    peer.ids.type=BT_HID_GENERIC;
    bt_adapter.data[0].base.pids=&peer.ids;
    bt_adapter.data[0].raw_src_mappings=maps;
    hid_parser(&bt_adapter.data[0],desc,size);
    struct hid_report *r=hid_parser_get_report(0,1);
    assert(r && r->len==3 && r->type==PAD);
    assert(hid_parser_get_report(0,2)==NULL);
}
static void inbound(chr_pad_report r) {
    /* Pinned native mapper reads 32 bits at byte offsets 0, 1, 2.
     * Back with aligned, zero padded buffer to model sufficiently large
     * packet storage while the logical value length remains exactly 3. */
    memcpy(input,r.bytes,3);
    bt_host_bridge(&peer,1,input,3);
}
static bool sink(void *ctx, chr_pad_report r) {
    unsigned flags=*(unsigned *)ctx;
    if (!(flags&1)) return false;
    if (flags&2) inbound(r);
    return true;
}
static void old_witnesses(void) {
    unsigned both=3;
    setup(lab18n_map,sizeof(lab18n_map));
    inbound((chr_pad_report){{0,0,0}});
    assert(consumed==0);
    inbound((chr_pad_report){{0,0,0}});
    assert(consumed==0);
    inbound((chr_pad_report){{0,0,0}});
    assert(consumed==1);
    unsigned mapped=0;
    const uint32_t old[4]={B(PAD_RB_DOWN),B(PAD_RB_RIGHT),B(PAD_RT),B(PAD_RB_LEFT)};
    for(unsigned i=0;i<4;i++) {
        inbound((chr_pad_report){{(uint8_t)(1u<<i),0,0}});
        assert((uint32_t)observed.btns[0].value==old[i]);
        mapped++;
    }
    printf("R09_BLUERETRO_OLD_MAP_WITNESS mapped=%u select_mask=%08x start_mask=%08x expected_select=%08x expected_start=%08x\n",
        mapped,old[2],old[3],B(PAD_MS),B(PAD_MM));
    setup(lab18n_map,sizeof(lab18n_map));
    chr_supervisor oldsup={0};
    assert(chr_sup_arm(&oldsup,1,CHR_PROOF_ALL,0));
    assert(chr_sup_tick(&oldsup,1,sink,&both)); /* first neutral ignored by receiver */
    assert(consumed==0);
    uint64_t t;
    for(unsigned i=2;i<4;i++) {
        assert(chr_sup_poll(&oldsup,i,&t));
        assert(chr_sup_reply(&oldsup,1,t,0x220,true,i));
        assert(chr_sup_tick(&oldsup,i,sink,&both));
    }
    assert(consumed==1);
    assert(observed.axes[AXIS_LX].value==0 && bt_adapter.data[0].base.axes_cal[AXIS_LX]==-127);
    assert(chr_sup_poll(&oldsup,4,&t));
    assert(chr_sup_reply(&oldsup,1,t,0x200,true,4));
    assert(chr_sup_tick(&oldsup,4,sink,&both));
    assert(observed.axes[AXIS_LX].value==-127);
    printf("R09_BLUERETRO_NEUTRAL_WITNESS consumed=%u calibration_x=%d released_x=%d\n",
        consumed,bt_adapter.data[0].base.axes_cal[AXIS_LX],observed.axes[AXIS_LX].value);
}
static void candidate_tests(void) {
    setup(chr_r09_sparse_map,sizeof(chr_r09_sparse_map));
    chr_r09_receiver_gate s={0};
    unsigned local_only=1,both=3,none=0;
    uint64_t t;
    assert(chr_r09_arm(&s,1,CHR_PROOF_ALL,0));
    assert(!chr_r09_peer_observed_ready(&s,1,true));
    assert(!chr_r09_poll(&s,0,&t));
    for(unsigned i=1;i<=3;i++) {
        assert(chr_r09_tick(&s,i,sink,&local_only));
        assert(!chr_r09_poll(&s,i,&t));
    }
    assert(consumed==0 && s.prime_local==3);
    assert(!chr_r09_peer_observed_ready(&s,1,false));
    /* Local count alone (including dropped reports) must not arm. */
    assert(!s.peer_ready);
    for(unsigned i=4;i<=6;i++) {
        assert(chr_r09_tick(&s,i,sink,&both));
        assert(!chr_r09_poll(&s,i,&t));
    }
    assert(consumed==1 && observed.axes[AXIS_LX].value==0 && observed.axes[AXIS_LY].value==0);
    assert(!chr_r09_peer_observed_ready(&s,2,true));
    /* Test-fixture proof: actual receiver function ran with neutral and
     * initialized both axes, not a real peer acknowledgment. */
    assert(atomic_test_bit(&bt_adapter.data[0].base.flags[PAD],BT_INIT));
    assert(chr_r09_peer_observed_ready(&s,1,true));
    assert(!chr_r09_peer_observed_ready(&s,1,true));
    unsigned samples=0;
    for(unsigned raw=0;raw<256;raw++) {
        uint64_t ms=10+raw;
        assert(chr_r09_poll(&s,ms,&t));
        assert(chr_r09_reply(&s,1,t,(uint16_t)(0x200|raw),true,ms));
        assert(chr_r09_tick(&s,ms,sink,&both));
        uint32_t expected=(raw&8?B(PAD_RB_DOWN):0)|(raw&4?B(PAD_RB_RIGHT):0)|
            (raw&2?B(PAD_MS):0)|(raw&1?B(PAD_MM):0);
        assert((uint32_t)observed.btns[0].value==expected);
        assert(observed.axes[AXIS_LX].value==127*((int)((raw>>5)&1u)-(int)((raw>>6)&1u)));
        assert(observed.axes[AXIS_LY].value==127*((int)((raw>>7)&1u)-(int)((raw>>4)&1u)));
        assert(observed.axes[AXIS_LY].meta->polarity==1);
        samples++;
    }
    printf("R09_BLUERETRO_CANDIDATE_PASS descriptor_bytes=%zu generic_states=%u payload_bytes=3 report_id=1\n",
        sizeof(chr_r09_sparse_map),samples);
    /* Active output then stop: no release before actual fixture neutral. */
    chr_r09_stop(&s);
    assert(!chr_r09_poll(&s,266,&t));
    assert(!chr_r09_remote_neutral(&s,1,true)); /* local drain not sent */
    assert(chr_r09_tick(&s,266,sink,&both));
    assert(observed.axes[AXIS_LX].value==0 && observed.axes[AXIS_LY].value==0 && !observed.btns[0].value);
    assert(!chr_r09_remote_neutral(&s,1,false));
    assert(!chr_r09_remote_neutral(&s,2,true));
    assert(chr_r09_remote_neutral(&s,1,true));
    assert(chr_sup_release_ok(&s.sup));
    assert(!chr_r09_arm(&s,1,CHR_PROOF_ALL,267));
    assert(chr_r09_arm(&s,2,CHR_PROOF_ALL,267));
    assert(!chr_r09_peer_observed_ready(&s,1,true));
    assert(!chr_r09_tick(&s,268,sink,&none));
    assert(s.sup.state==CHR_SUP_DRAIN && !s.peer_ready);
    chr_r09_lost(&s);
    assert(!chr_r09_remote_neutral(&s,2,false));
    assert(!chr_r09_remote_neutral(&s,1,true));
    assert(chr_r09_remote_neutral(&s,2,true)); /* external independent proof required */
    assert(chr_sup_release_ok(&s.sup));
    assert(chr_r09_arm(&s,3,CHR_PROOF_ALL,269));
    assert(!chr_r09_reply(&s,3,999,0x200,true,270)); /* unsolicited during prime */
    assert(s.sup.state==CHR_SUP_DRAIN);
    assert(!chr_r09_poll(&s,270,&t));
    puts("R09_RECEIVER_GATE_PASS local_only_drop blocked; independent proof required; stale epochs, stop/drain, send failure, link loss, unsolicited prime reply blocked");
}
int main(void) {
    old_witnesses();
    candidate_tests();
    hid_parser_free_reports(0);
    return 0;
}
