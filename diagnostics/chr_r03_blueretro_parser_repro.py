#!/usr/bin/env python3
"""Compile exact pinned BlueRetro HID parser against host stubs and Lab18N MAP.

No radio, drivers, firmware, or device access. Source files are supplied from
pinned checkouts; original parser is not edited or vendored in this repository.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile

PINS = {
    "main/adapter/hid_parser.c": "3520ade12578364aafa93416cb53801d500e1aefe6d78c958d7ee9e9ef159b34",
    "main/adapter/hid_parser.h": "6258ec7c7efd3bd11617da8f7230dd9f098f75208c09ceb084cf8dea49b08177",
    "main/zephyr/usb_hid.h": "e307055bb1d333f0d4c747c6c429436b130ed42809f5672b134bc6da70191d8c",
    "main/adapter/adapter.h": "76903601ee880d9db59b1f2959bc0f88368476116e78b975f3796919c663be1a",
}
PROFILE = "fd716ef28bf972769cb34b8137837bcd13890f559d3f775117afd2c4a41a2433"

# Minimal ABI shim for the fields actually referenced by hid_parser.c.
# Types, field values and limits checked against the supplied adapter.h.
STUBS = {
    "adapter.h": """#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#define BT_MAX_DEV 7
#define REPORT_MAX_USAGE 24
#define HID_MAX_REPORT 10
enum { BT_NONE=-1, BT_HID_GENERIC, BT_PS3, BT_WII, BT_PS, BT_SW, BT_SW2, BT_TYPE_MAX };
enum { REPORT_NONE=-1, KB, MOUSE, PAD, RUMBLE, REPORT_MAX };
enum { HID_IN=0, HID_OUT, HID_TAG_CNT };
struct hid_usage {
    uint32_t usage_page, usage, usage_max, flags, bit_offset, bit_size;
    int32_t logical_min, logical_max;
};
struct hid_report {
    uint32_t id, len, tag, usage_cnt, type;
    struct hid_usage usages[REPORT_MAX_USAGE];
};
struct bt_ids { int32_t id, out_idx, type; uint32_t subtype, report_type; };
struct bt_data_base { struct bt_ids *pids; uint16_t vid, pid; };
struct bt_data { struct bt_data_base base; struct hid_report *reports[REPORT_MAX]; };
""",
    "esp_heap_caps.h": """#include <stdlib.h>
#define MALLOC_CAP_32BIT 1
static inline void *heap_caps_aligned_alloc(size_t alignment, size_t size, unsigned caps) {
    (void)alignment; (void)caps;
    return calloc(1, size);
}
""",
    "tools/util.h": "",
    "bluetooth/mon.h": "#define bt_mon_log(...) ((void)0)\n",
    "tests/cmds.h": "#define TESTS_CMDS_LOG(...) ((void)0)\n",
}
HARNESS = r"""
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include "adapter.h"
#define BLUERETRO 1
/* Suppress target-specific logging formats; actual parser is unchanged. */
#define printf(...) ((void)0)
#include "hid_parser.c"
#undef printf
#include "lab18n_map.h"

int main(void) {
    struct bt_ids ids = { .id = 0, .type = BT_HID_GENERIC };
    struct bt_data data = { .base = { .pids = &ids, .vid = 0, .pid = 0 } };
    hid_parser(&data, lab18n_map, sizeof(lab18n_map));
    struct hid_report *r = hid_parser_get_report(0, 1);
    assert(r && r->id == 1 && r->len == 3 && r->tag == HID_IN);
    assert(r->type == PAD && r->usage_cnt == 3);
    assert(r->usages[0].usage_page == 9 && r->usages[0].usage == 1);
    assert(r->usages[0].usage_max == 8);
    assert(r->usages[0].bit_offset == 0 && r->usages[0].bit_size == 8);
    assert(r->usages[0].logical_min == 0 && r->usages[0].logical_max == 1);
    for (int i = 1; i <= 2; ++i) {
        assert(r->usages[i].usage_page == 1 && r->usages[i].usage == (uint32_t)(0x2f+i));
        assert(r->usages[i].bit_offset == (uint32_t)i*8 && r->usages[i].bit_size == 8);
        assert(r->usages[i].logical_min == -127 && r->usages[i].logical_max == 127);
        assert(r->usages[i].flags == 2);
    }
    assert(hid_parser_get_report(0, 2) == NULL);
    hid_parser_load_report(&data, 1);
    assert(data.reports[PAD] == r && data.reports[KB] == NULL && data.reports[MOUSE] == NULL);
    puts("PASS: exact Lab18N descriptor classified PAD by pinned BlueRetro parser");
    printf("map_bytes=%zu report_id=%u payload_bytes=%u usages=%u\n",
        sizeof(lab18n_map), r->id, r->len, r->usage_cnt);
    puts("PASS: 8 buttons offset 0; signed X offset 8; signed Y offset 16; ID 2 absent");
    hid_parser_free_reports(0);
    assert(hid_parser_get_report(0, 1) == NULL);
    puts("PASS: parser report freed; no Bluetooth or physical test performed");
    return 0;
}
"""


def read_exact(path, pin):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != pin:
        raise ValueError(f"source hash mismatch: {path}")
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("blueretro", type=Path, help="pinned root checkout")
    p.add_argument("profile", type=Path, help="pinned Lab18N Profile.java")
    p.add_argument("--cc", default="cc")
    a = p.parse_args()
    verified = {path: read_exact(a.blueretro / path, pin) for path, pin in PINS.items()}
    profile = read_exact(a.profile, PROFILE).decode("utf-8")
    # MAP declaration only, directly recovered from source, never hand-copied.
    match = re.search(r"private static final byte\[\] MAP = \{([^}]+)\};", profile)
    if match is None:
        raise ValueError("MAP missing")
    raw = [int(v, 16) for v in re.findall(r"0x([0-9a-fA-F]{2})\b", match.group(1))]
    if len(raw) != 41:
        raise ValueError("unexpected descriptor length")
    print("lab18n_map_sha256=" + hashlib.sha256(bytes(raw)).hexdigest(), flush=True)
    with tempfile.TemporaryDirectory(prefix="chr-r03-") as tmp:
        root = Path(tmp)
        for path, name in [("main/adapter/hid_parser.c", "hid_parser.c"),
                           ("main/adapter/hid_parser.h", "hid_parser.h"),
                           ("main/zephyr/usb_hid.h", "zephyr/usb_hid.h")]:
            dst = root/name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(verified[path])
        for name, content in STUBS.items():
            dst = root/name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(content, encoding="utf-8")
        (root/"lab18n_map.h").write_text("static uint8_t lab18n_map[] = {" +
            ",".join(hex(v) for v in raw) + "};\n", encoding="utf-8")
        (root/"harness.c").write_text(HARNESS, encoding="utf-8")
        subprocess.run([a.cc, "-std=c11", "-O0", "-fsanitize=undefined",
                        "-fno-sanitize-recover=all", "-I", tmp, str(root/"harness.c"),
                        "-o", str(root/"harness")], check=True, timeout=30)
        subprocess.run([str(root/"harness")], check=True, timeout=5)


if __name__ == "__main__":
    main()
