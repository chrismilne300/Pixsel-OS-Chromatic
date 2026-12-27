#include "md_transport.h"
#include "md_hat.h"
#include "esp_hidd.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

/* HIDD API mocks only; actual IDF parser used by adapter's inspection op. */
struct esp_hidd_dev_s { bool connected, fail, drop; unsigned calls, delivered; uint8_t last[2]; };
static esp_hidd_dev_t fake;
static esp_hidd_dev_t *dev=&fake;
static chr_r09_receiver_gate gate;
static uint64_t ticket;
static unsigned checks;
#define CHECK(x) do { assert(x); ++checks; } while(0)
extern int chr_r10_link_probe(unsigned,esp_hidd_dev_t **,chr_r09_receiver_gate *,uint64_t,uint64_t,uint64_t *,uint16_t,unsigned,bool);
int nimble_port_init(void) {CHECK(!"NimBLE cannot execute in host harness");return -1;}
int nimble_port_deinit(void) {CHECK(!"NimBLE cannot execute in host harness");return -1;}
esp_err_t esp_hidd_dev_init(const esp_hid_device_config_t *config,esp_hid_transport_t t,esp_event_handler_t cb,esp_hidd_dev_t **out) {
    CHECK(t==ESP_HID_TRANSPORT_BLE && !cb && out && config);
    CHECK(config->version==2 && config->report_maps_len==1);
    CHECK(config->report_maps[0].len==sizeof(chr_r09b_md_hat_map));
    CHECK(!memcmp(config->report_maps[0].data,chr_r09b_md_hat_map,sizeof(chr_r09b_md_hat_map)));
    *out=&fake; return ESP_OK;
}
esp_err_t esp_hidd_dev_deinit(esp_hidd_dev_t *d) {(void)d;CHECK(!"deinit not a host lifecycle test");return -1;}
bool esp_hidd_dev_connected(esp_hidd_dev_t *d) {CHECK(d==&fake);return d->connected;}
esp_err_t esp_hidd_dev_input_set(esp_hidd_dev_t *d,size_t map,size_t id,uint8_t *data,size_t n) {
    CHECK(d==&fake && d->connected && map==0 && id==1 && data && n==2);
    CHECK(!(data[0]&0xf0) && data[1]<=8);
    memcpy(d->last,data,2);d->calls++;
    if(d->fail)return -1;
    if(!d->drop)d->delivered++;
    return ESP_OK;
}
static bool op(unsigned operation,uint64_t epoch,uint64_t ms,uint16_t raw,bool proof) {
    return chr_r10_link_probe(operation,&dev,&gate,epoch,ms,&ticket,raw,CHR_PROOF_ALL,proof)!=0;
}
static void neutral(void) {CHECK(fake.last[0]==0 && fake.last[1]==8);}
static void setup(void) {
    memset(&gate,0,sizeof(gate));memset(&fake,0,sizeof(fake));fake.connected=true;dev=&fake;
    CHECK(op(6,1,0,0,true));CHECK(!op(8,1,0,0,true));CHECK(!op(7,1,0,0,true));
    CHECK(op(2,1,1,0,true));neutral();
    CHECK(op(2,1,2,0,true));neutral();CHECK(!op(7,1,2,0,true));
    CHECK(op(2,1,3,0,true));neutral();CHECK(!op(7,1,3,0,false));
    CHECK(!op(8,1,3,0,true));CHECK(!op(7,2,3,0,true));
    CHECK(fake.delivered==3);CHECK(op(7,1,3,0,true)); /* external fixture proof */
}
static void active(void) {
    CHECK(op(8,1,4,0,true));CHECK(op(9,1,4,0x228,true));CHECK(op(2,1,4,0,true));
    CHECK(fake.last[0]==1 && fake.last[1]==2);
}
static void drain(uint64_t ms) {
    CHECK(gate.sup.state==CHR_SUP_DRAIN && !gate.peer_ready);
    CHECK(!op(8,1,ms,0,true));CHECK(!op(12,1,ms,0,true));
    CHECK(op(2,1,ms,0,true));neutral();
    CHECK(!op(12,1,ms,0,false));CHECK(!op(12,2,ms,0,true));
    CHECK(op(12,1,ms,0,true));CHECK(chr_sup_release_ok(&gate.sup));
}
static bool direct_sink(void *ctx,unsigned map,unsigned id,uint8_t *data,size_t n) {
    CHECK(ctx==&fake && map==0 && id==1 && n==2);
    memcpy(fake.last,data,n);fake.calls++;return !fake.fail;
}
int main(void) {
    /* Actual parser inspection and fake config initialization. */
    for(unsigned i=0;i<32;i++)CHECK(!op(5,0,0,0,false));
    CHECK(!op(1,0,0,0,false));
    setup();
    for(unsigned raw=0;raw<256;raw++) {
        unsigned ms=10+raw;
        CHECK(op(8,1,ms,0,true));CHECK(op(9,1,ms,(uint16_t)(0x200|raw),true));CHECK(op(2,1,ms,0,true));
        int x=(int)((raw>>5)&1)-(int)((raw>>6)&1),y=(int)((raw>>7)&1)-(int)((raw>>4)&1);
        unsigned want=8;
        if(y<0)want=x<0?7:x>0?1:0;
        else if(y>0)want=x<0?5:x>0?3:4;
        else if(x<0)want=6;else if(x>0)want=2;
        unsigned btn=((raw>>3)&1)|(((raw>>2)&1)<<1)|(((raw>>1)&1)<<2)|((raw&1)<<3);
        CHECK(fake.last[0]==btn && fake.last[1]==want);
    }
    /* Stop after active. Neutral exact 00 08, not old 3-byte zero. */
    CHECK(!op(10,1,266,0,true));drain(266);
    CHECK(!op(6,1,267,0,true));CHECK(op(6,2,267,0,true));
    CHECK(op(2,2,268,0,true));neutral();
    CHECK(!op(7,1,268,0,true));CHECK(!op(8,2,268,0,true));
    /* Local accepted but dropped neutral is not proof. */
    memset(&gate,0,sizeof(gate)); memset(&fake,0,sizeof(fake));fake.connected=true;fake.drop=true;
    CHECK(op(6,1,0,0,true));for(unsigned i=1;i<=3;i++){CHECK(op(2,1,i,0,true));neutral();}
    CHECK(fake.calls==3 && fake.delivered==0);CHECK(!op(8,1,3,0,true));CHECK(!op(7,1,3,0,false));
    CHECK(!op(9,1,4,0x228,true));fake.drop=false;drain(4);
    /* Every 10-bit status word plus malformed 0x400 through actual path. */
    unsigned rejected=0;
    for(unsigned raw=0;raw<=0x400;raw++) {
        setup();active();CHECK(op(8,1,5,0,true));
        bool good=raw<=0x3ff && (raw&0x300)==0x200;
        CHECK(op(9,1,5,(uint16_t)raw,true)==good);
        if(!good){drain(5);++rejected;}else{CHECK(op(2,1,5,0,true));}
    }
    /* invalid atomic proof, stale ticket, wrong epoch, duplicate response */
    setup();active();CHECK(op(8,1,5,0,true));CHECK(!op(9,1,5,0x228,false));drain(5);
    setup();active();CHECK(op(8,1,5,0,true));ticket--;CHECK(!op(9,1,5,0x228,true));drain(5);
    setup();active();CHECK(op(8,1,5,0,true));CHECK(!op(9,2,5,0x228,true));drain(5);
    setup();active();CHECK(!op(9,1,5,0x228,true));drain(5);
    /* deadline -> immediate neutral; proof release only after local drain. */
    setup();active();CHECK(op(8,1,5,0,true));CHECK(op(2,1,36,0,true));neutral();CHECK(gate.sup.state==CHR_SUP_DRAIN);
    CHECK(!op(12,1,36,0,false));CHECK(op(12,1,36,0,true));
    /* stale age neutral at >100ms; exact threshold not measured physical time. */
    setup();active();CHECK(op(2,1,104,0,true));CHECK(fake.last[0]==1);CHECK(op(2,1,105,0,true));neutral();
    /* clock regression -> drain, release */
    setup();active();CHECK(op(2,1,3,0,true));neutral();CHECK(gate.sup.state==CHR_SUP_DRAIN);CHECK(op(12,1,4,0,true));
    /* Send failure may be active attempt: sink rejection -> drain, subsequent
       attempts all neutral. Delivery never inferred. */
    setup();active();fake.fail=true;CHECK(!op(2,1,5,0,true));CHECK(gate.sup.state==CHR_SUP_DRAIN);
    CHECK(!op(2,1,6,0,true));neutral();CHECK(!op(12,1,6,0,true));
    fake.fail=false;drain(7);
    /* Missing connection before first neutral: no API call. */
    memset(&gate,0,sizeof(gate));fake.connected=false;unsigned calls=fake.calls;
    CHECK(op(6,1,0,0,true));CHECK(!op(2,1,1,0,true));CHECK(fake.calls==calls && gate.sup.state==CHR_SUP_DRAIN);
    fake.connected=true;drain(2);
    /* Loss with held input: no further send; stale remote cannot be ruled out. */
    setup();active();CHECK(!op(11,1,5,0,true));calls=fake.calls;fake.connected=false;
    CHECK(!op(8,1,5,0,true));CHECK(!op(2,1,5,0,true));CHECK(fake.calls==calls);
    CHECK(!op(12,1,5,0,false));CHECK(!op(12,2,5,0,true));CHECK(op(12,1,5,0,true));
    /* Invalid normalized input at encoder itself attempts only neutral and fails. */
    fake.fail=false;CHECK(!chr_md_send_normalized(direct_sink,&fake,(chr_pad_report){{0x10,0,0}}));neutral();
    CHECK(!chr_md_send_normalized(direct_sink,&fake,(chr_pad_report){{0,0x80,0}}));neutral();
    CHECK(!chr_md_send_normalized(direct_sink,&fake,(chr_pad_report){{0,0,1}}));neutral();
    CHECK(!chr_md_send_normalized(NULL,&fake,(chr_pad_report){{0,0,0}}));
    printf("R10_MD_HOST_PASS raw_states=256 invalid_status_cases=%u descriptor_parses=32 checks=%u exact neutral=0008 report_id=1 value_bytes=2 fault_routes=PASS\n",rejected,checks);
    return 0;
}
