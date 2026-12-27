#include <assert.h>
#include <stdio.h>
#include "esp_hid_common.h"
#include "candidate_map.h"
#include "md_hat.h"
int main(void) {
    for(unsigned i=0;i<32;i++) {
        esp_hid_report_map_t *m=esp_hid_parse_report_map(chr_r09_sparse_map,sizeof(chr_r09_sparse_map));
        assert(m && m->appearance==ESP_HID_APPEARANCE_GAMEPAD && m->usage==ESP_HID_USAGE_GAMEPAD);
        assert(m->reports_len==1);
        const esp_hid_report_item_t *r=m->reports;
        assert(r->report_id==1 && r->report_type==ESP_HID_REPORT_TYPE_INPUT &&
            r->protocol_mode==ESP_HID_PROTOCOL_MODE_REPORT && r->value_len==3 &&
            r->usage==ESP_HID_USAGE_GAMEPAD);
        esp_hid_free_report_map(m);
    }
    puts("R09_ESP_IDF_CANDIDATE_PASS parse_free_iterations=32 descriptor_bytes=55 payload_bytes=3 report_id=1");
    for(unsigned i=0;i<32;i++) {
        esp_hid_report_map_t *m=esp_hid_parse_report_map(chr_r09b_md_hat_map,sizeof(chr_r09b_md_hat_map));
        assert(m && m->appearance==ESP_HID_APPEARANCE_GAMEPAD && m->usage==ESP_HID_USAGE_GAMEPAD);
        assert(m->reports_len==1);
        const esp_hid_report_item_t *r=m->reports;
        assert(r->report_id==1 && r->report_type==ESP_HID_REPORT_TYPE_INPUT &&
            r->protocol_mode==ESP_HID_PROTOCOL_MODE_REPORT && r->value_len==2 &&
            r->usage==ESP_HID_USAGE_GAMEPAD);
        esp_hid_free_report_map(m);
    }
    printf("R09B_ESP_IDF_MD_HAT_PASS parse_free_iterations=32 descriptor_bytes=%zu payload_bytes=2 report_id=1\n",sizeof(chr_r09b_md_hat_map));
}
