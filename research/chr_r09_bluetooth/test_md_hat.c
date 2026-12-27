#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "adapter/adapter.h"
#include "adapter/config.h"
#include "adapter/hid_parser.h"
#include "adapter/wireless/hid_generic.h"
#include "adapter/wired/genesis.h"
#include "tools/util.h"
#include "md_hat.h"
#include "candidate_map.h"

struct bt_dev {struct bt_ids ids;};
struct bt_adapter bt_adapter={0};
struct wired_adapter wired_adapter={0};
struct config config;
static struct bt_dev peer;
static struct raw_src_mapping maps[REPORT_MAX];
static struct wireless_ctrl input_ctrl;
static struct wired_ctrl output_ctrl[WIRED_MAX_DEV];
struct wireless_ctrl *ctrl_input=&input_ctrl;
struct wired_ctrl *ctrl_output=output_ctrl;
static unsigned consumed,report_len;
static _Alignas(4) uint8_t padded[8];

/* Exact hash-gated upstream functions from config.c and adapter.c, unchanged.
 * No configuration file I/O. Only default in-memory mapping. */
#include "upstream_md_fragments.h"
void sys_mgr_cmd(unsigned unused) {(void)unused;assert(!"unexpected wired reset");}

/* One-port default bridge fixture: use actual subfunctions. Not macro
 * handling, transport, GPIO bus, system manager, or other configurations. */
void adapter_bridge(struct bt_data *d) {
    assert(d->base.input_len==report_len);
    assert(hid_to_generic(d,ctrl_input)==0);
    genesis_meta_init(ctrl_output);
    uint32_t mask=adapter_mapping(&config.in_cfg[0]);
    assert((mask&~1u)==0);
    if(mask&1) {
        ctrl_output[0].index=0;
        genesis_from_generic(config.out_cfg[0].dev_mode,&ctrl_output[0],&wired_adapter.data[0]);
    }
    consumed++;
}
#include "upstream_bridge_fragment.h"

static void setup(const uint8_t *map,size_t n,unsigned len) {
    hid_parser_free_reports(0);
    memset(&peer,0,sizeof(peer));memset(maps,0,sizeof(maps));
    memset(&bt_adapter,0,sizeof(bt_adapter));memset(&wired_adapter,0,sizeof(wired_adapter));
    memset(&config,0,sizeof(config));memset(&input_ctrl,0,sizeof(input_ctrl));
    memset(output_ctrl,0,sizeof(output_ctrl));memset(padded,0,sizeof(padded));
    config_init_struct(&config);
    assert(config.global_cfg.multitap_cfg==MT_NONE && config.out_cfg[0].dev_mode==DEV_PAD);
    wired_adapter.system_id=GENESIS;
    genesis_init_buffer(DEV_PAD,&wired_adapter.data[0]);
    peer.ids.type=BT_HID_GENERIC;
    bt_adapter.data[0].base.pids=&peer.ids;bt_adapter.data[0].raw_src_mappings=maps;
    /* parser has non-const map parameter; protect map with mutable local copy */
    uint8_t desc[128];assert(n<=sizeof(desc));memcpy(desc,map,n);
    hid_parser(&bt_adapter.data[0],desc,n);
    struct hid_report *r=hid_parser_get_report(0,1);
    assert(r && r->type==PAD && r->len==len && hid_parser_get_report(0,2)==NULL);
    consumed=0;report_len=len;
}
static void send(const uint8_t *p) {
    memcpy(padded,p,report_len);bt_host_bridge(&peer,1,padded,report_len);
}
static void read_output(uint32_t *v) {memcpy(v,wired_adapter.data[0].output,3*sizeof(uint32_t));}
static void compare_output(uint32_t *want) {
    uint32_t got[3];read_output(got);assert(!memcmp(got,want,sizeof(got)));
}
static void old_axes(void) {
    setup(chr_r09_sparse_map,sizeof(chr_r09_sparse_map),3);
    uint32_t idle[3];read_output(idle);
    uint8_t neutral[3]={0};
    for(unsigned i=0;i<3;i++)send(neutral);
    uint8_t right[3]={0,0x7f,0};send(right);
    assert(ctrl_input->axes[AXIS_LX].value==127);
    compare_output(idle);
    printf("R09B_MD_OLD_AXIS_DIRECTION_FAIL_WITNESS generic_x=%d native_output_unchanged=1\n",ctrl_input->axes[AXIS_LX].value);
}
static void candidate(void) {
    setup(chr_r09b_md_hat_map,sizeof(chr_r09b_md_hat_map),2);
    uint32_t idle[3];read_output(idle);
    uint8_t neutral[2]={0,8};
    /* Deliberately deliver non-neutral third report (first mapper invocation)
     * to prove the axis-free hat has no centering calibration dependency. */
    send(neutral);send(neutral);
    uint8_t first[2]={0,2};send(first);
    assert(consumed==1);
    uint32_t right[3]={idle[0]&~(1u<<23),idle[1],idle[2]};
    compare_output(right);
    assert(!input_ctrl.axes[AXIS_LX].meta && !input_ctrl.axes[AXIS_LY].meta);
    send(neutral);compare_output(idle);
    chr_pad_session p={0};chr_pad_set_session(&p,true,true);
    for(unsigned raw=0;raw<256;raw++) {
        assert(chr_pad_sample(&p,(uint16_t)(0x200|raw),raw));
        chr_r09b_hat_report h;
        assert(chr_r09b_hat_from_pad(chr_pad_current(&p,raw),&h));
        send(h.bytes);
        unsigned up=((raw>>4)&1u)&&!((raw>>7)&1u);
        unsigned down=((raw>>7)&1u)&&!((raw>>4)&1u);
        unsigned left=((raw>>6)&1u)&&!((raw>>5)&1u);
        unsigned rightp=((raw>>5)&1u)&&!((raw>>6)&1u);
        uint32_t want[3]={idle[0],idle[1],idle[2]};
        if(up){want[0]&=~(1u<<3);want[1]&=~(1u<<3);}
        if(down){want[0]&=~(1u<<5);want[1]&=~(1u<<5);}
        if(left)want[0]&=~(1u<<18);
        if(rightp)want[0]&=~(1u<<23);
        if(raw&8)want[1]&=~(1u<<26); /* A */
        if(raw&4)want[0]&=~(1u<<26); /* B */
        if(raw&2)want[2]&=~(1u<<23); /* MODE phase */
        if(raw&1)want[1]&=~(1u<<27); /* Start */
        compare_output(want);
    }
    send(neutral);compare_output(idle);
    chr_r09b_hat_report bad;
    assert(!chr_r09b_hat_from_pad((chr_pad_report){{0x10,0,0}},&bad));
    assert(bad.bytes[0]==0 && bad.bytes[1]==8);
    assert(!chr_r09b_hat_from_pad((chr_pad_report){{0,0x80,0}},&bad));
    assert(bad.bytes[0]==0 && bad.bytes[1]==8);
    printf("R09B_MD_HAT_PASS descriptor_bytes=%zu payload_bytes=2 states=256 native_shadow_words=768 first_active_no_axis_cal=1 final_neutral=1\n",sizeof(chr_r09b_md_hat_map));
}
int main(void) {old_axes();candidate();hid_parser_free_reports(0);return 0;}
