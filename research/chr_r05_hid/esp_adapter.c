/* LINK-ONLY footprint experiment. No caller, boot hook, GAP setup, advertising,
 * pairing, GATT security/CCC approval, FPGA access, or production entry point.
 * Never execute on hardware. The exported function is a link root ONLY. */
#include <stddef.h>
#include "esp_hidd.h"
#include "esp_hid_common.h"
#include "nimble/nimble_port.h"
#include "tx_policy.h"
static const uint8_t map[]={
    0x05,0x01,0x09,0x05,0xa1,0x01,0x85,0x01,
    0x05,0x09,0x19,0x01,0x29,0x08,0x15,0x00,0x25,0x01,
    0x75,0x01,0x95,0x08,0x81,0x02,
    0x05,0x01,0x09,0x30,0x09,0x31,0x15,0x81,0x25,0x7f,
    0x75,0x08,0x95,0x02,0x81,0x02,0xc0
};
_Static_assert(sizeof(map)==41,"Lab18N map length");
static esp_hid_raw_report_map_t maps[]={{.data=map,.len=sizeof(map)}};
static const esp_hid_device_config_t config={
    .vendor_id=0,.product_id=0,.version=1,
    .device_name="Pixsel Chromatic Lab",.manufacturer_name="Pixsel Studios",
    .serial_number="LAB-ONLY",.report_maps=maps,.report_maps_len=1
};
/* The policy only treats ESP_OK as LOCAL API acceptance, not delivery. */
static bool local_sink(void *ctx, chr_pad_report r) {
    esp_hidd_dev_t *dev=ctx;
    return dev && esp_hidd_dev_connected(dev) &&
        esp_hidd_dev_input_set(dev,0,CHR_PAD_REPORT_ID,r.bytes,sizeof(r.bytes))==ESP_OK;
}
/* Not exposed in headers; intentionally uncalled. Separate link operations only,
 * NOT a valid initialization or teardown sequence. */
int chr_r05_link_probe(unsigned op,esp_hidd_dev_t **dev,chr_tx_policy *p,
                       uint16_t raw,uint64_t ms) {
    switch(op) {
    case 0: return nimble_port_init();
    case 1: return esp_hidd_dev_init(&config,ESP_HID_TRANSPORT_BLE,NULL,dev);
    case 2: return chr_tx_tick(p,ms,local_sink,*dev);
    case 3: return esp_hidd_dev_deinit(*dev);
    case 4: return nimble_port_deinit();
    case 5: {
        esp_hid_report_map_t *parsed=esp_hid_parse_report_map(map,sizeof(map));
        if(!parsed) return -1;
        esp_hid_free_report_map(parsed);
        return 0;
    }
    case 6: return chr_tx_sample(p,raw,ms);
    case 7: chr_tx_session(p,ms,false,false,false); return 0;
    default: return -1;
    }
}
