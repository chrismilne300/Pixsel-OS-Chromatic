#!/usr/bin/env python3
"""Run pinned Espressif HID parser on Lab18N report map, offline."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
PINS={
 "components/esp_hid/include/esp_hid_common.h":"a0cbb114b903091db9b2f9b7855d2595f479ee8f2f709ba28cf2e6d99dfcba05",
 "components/esp_hid/src/esp_hid_common.c":"af20d5b8e3c571d9aa003fdcee2eb4f164c3c419b0149941be92f1f3c3322af6",
}
HARNESS=r'''
#include <assert.h>
#include <stdio.h>
#include "esp_hid_common.h"
#include "map.h"
int main(void) {
    for(unsigned i=0;i<32;i++) {
        esp_hid_report_map_t *m=esp_hid_parse_report_map(map,sizeof(map));
        assert(m);
        assert(m->appearance==ESP_HID_APPEARANCE_GAMEPAD);
        assert(m->usage==ESP_HID_USAGE_GAMEPAD);
        assert(m->reports_len==1);
        const esp_hid_report_item_t *r=m->reports;
        assert(r->report_id==1 && r->report_type==ESP_HID_REPORT_TYPE_INPUT);
        assert(r->protocol_mode==ESP_HID_PROTOCOL_MODE_REPORT);
        assert(r->value_len==3 && r->usage==ESP_HID_USAGE_GAMEPAD);
        if(!i) printf("appearance=0x%04x report_id=%u payload_bytes=%u reports=%u\n",
                       m->appearance,r->report_id,r->value_len,m->reports_len);
        esp_hid_free_report_map(m);
    }
    puts("PASS: 32/32 actual Espressif parser parse/free iterations");
}
'''
a=argparse.ArgumentParser(description=__doc__)
a.add_argument("idf",type=Path)
args=a.parse_args()
source_dir=Path(__file__).resolve().parent.parent/"research/chr_r05_hid"
desc=(source_dir/"esp_adapter.c").read_text().split("map[]={",1)[1].split("};",1)[0]
data=bytes(int(v,16) for v in re.findall(r"0x[0-9a-f]+",desc))
assert hashlib.sha256(data).hexdigest()=="207597e6bae300a957f5af3a9eb9e90ec689111e38da8a71bf91c1c6d511dd19"
with tempfile.TemporaryDirectory(prefix="chr-r05-parser-") as t:
    root=Path(t)
    for path,pin in PINS.items():
        b=(args.idf/path).read_bytes()
        assert hashlib.sha256(b).hexdigest()==pin,path
        (root/Path(path).name).write_bytes(b)
    # ESP logging/error stubs only; compile original parser as supplied.
    (root/"esp_log.h").write_text("#include <stdlib.h>\n#define ESP_LOGE(...) ((void)0)\n")
    (root/"esp_err.h").write_text("")
    (root/"map.h").write_text("static const uint8_t map[]={"+",".join(hex(v) for v in data)+"};\n")
    (root/"harness.c").write_text(HARNESS)
    subprocess.run(["cc","-std=c11","-O1","-g","-fsanitize=undefined","-fno-sanitize-recover=all","-I",t,str(root/"esp_hid_common.c"),str(root/"harness.c"),"-o",str(root/"probe")],check=True)
    subprocess.run([str(root/"probe")],check=True)
