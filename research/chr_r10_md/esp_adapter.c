/* Disconnected footprint/link-only root. No callsite, GAP setup,
 * advertising, pairing, CCC approval, boot hook, UART or FPGA access.
 * Never call these independent link operations on hardware. */
#include "esp_hidd.h"
#include "esp_hid_common.h"
#include "nimble/nimble_port.h"
#include "md_hat.h"
#include "md_transport.h"
_Static_assert(sizeof(chr_r09b_md_hat_map)==70,"qualified R09B descriptor");
static esp_hid_raw_report_map_t maps[]={{.data=chr_r09b_md_hat_map,.len=sizeof(chr_r09b_md_hat_map)}};
static const esp_hid_device_config_t config={
    .vendor_id=0,.product_id=0,.version=2,
    .device_name="Pixsel Chromatic MD Lab",.manufacturer_name="Pixsel Studios",
    .serial_number="LAB-MD-HAT-ONLY",.report_maps=maps,.report_maps_len=1
};
/* Profile metadata is deliberately distinct from old Lab18N, not evidence
 * of peer HID-cache invalidation. No lifecycle or security implementation. */
static bool local_sink(void *ctx,unsigned map,unsigned id,uint8_t *value,size_t n) {
    esp_hidd_dev_t *dev=ctx;
    if(map!=CHR_MD_MAP_INDEX || id!=CHR_MD_REPORT_ID || n!=CHR_MD_VALUE_BYTES || !value ||
       (value[0]&0xf0) || value[1]>8 || !dev || !esp_hidd_dev_connected(dev)) return false;
    return esp_hidd_dev_input_set(dev,map,id,value,n)==ESP_OK;
}

static int inspect_map(void) {
    esp_hid_report_map_t *p=esp_hid_parse_report_map(chr_r09b_md_hat_map,sizeof(chr_r09b_md_hat_map));
    if(!p)return -1;
    bool valid=p->appearance==ESP_HID_APPEARANCE_GAMEPAD && p->usage==ESP_HID_USAGE_GAMEPAD &&
        p->reports_len==1 && p->reports && p->reports[0].report_id==CHR_MD_REPORT_ID &&
        p->reports[0].report_type==ESP_HID_REPORT_TYPE_INPUT &&
        p->reports[0].protocol_mode==ESP_HID_PROTOCOL_MODE_REPORT &&
        p->reports[0].value_len==CHR_MD_VALUE_BYTES &&
        p->reports[0].usage==ESP_HID_USAGE_GAMEPAD;
    esp_hid_free_report_map(p);
    return valid?0:-1;
}
/* No public header, link-only operations. Evidence booleans and proof flags
 * MUST NOT be inferred on hardware; all currently unqualified. */
int chr_r10_link_probe(unsigned op,esp_hidd_dev_t **dev,chr_r09_receiver_gate *s,
            uint64_t epoch,uint64_t ms,uint64_t *ticket,uint16_t raw,
            unsigned proofs,bool independently_verified) {
    switch(op) {
    case 0: return nimble_port_init();
    case 1: return dev?esp_hidd_dev_init(&config,ESP_HID_TRANSPORT_BLE,NULL,dev):-1;
    case 2: return s?chr_md_tick(s,ms,local_sink,dev?*dev:NULL):0;
    case 3: return dev&&*dev?esp_hidd_dev_deinit(*dev):-1;
    case 4: return nimble_port_deinit();
    case 5: return inspect_map();
    case 6: return s?chr_r09_arm(s,epoch,proofs,ms):0;
    case 7: return s?chr_r09_peer_observed_ready(s,epoch,independently_verified):0;
    case 8: return s?chr_r09_poll(s,ms,ticket):0;
    case 9: return s&&ticket?chr_r09_reply(s,epoch,*ticket,raw,independently_verified,ms):0;
    case 10: if(s)chr_r09_stop(s);return 0;
    case 11: if(s)chr_r09_lost(s);return 0;
    case 12: return s?chr_r09_remote_neutral(s,epoch,independently_verified):0;
    default: return -1;
    }
}
