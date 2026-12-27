#!/usr/bin/env python3
"""Host-only regression of the exact pinned upstream diskio.c. No hardware IO.

Pass a local copy of diskio.c from the source pin documented in CHR-R02.
The original source is not distributed or modified. Host C stubs isolate SPI.
"""
from pathlib import Path
import argparse
import hashlib
import subprocess
import tempfile

SHA256 = "d13695ff34bd1a8d4055d6a071951137f55e22d71466bf972928ca2f7a854d0c"
STUBS = {
    "gbdk/platform.h": "#include <stdint.h>\n",
    "diskio.h": """#include <stdint.h>
#define PF_USE_WRITE 0
typedef uint8_t DSTATUS;
typedef enum { RES_OK=0, RES_ERROR, RES_NOTRDY, RES_PARERR } DRESULT;
#define STA_NOINIT 1
""",
    "spi.h": """#include <stdint.h>
void mock_cs(int high);
uint8_t mock_spi(uint8_t b);
#define CS_HIGH() mock_cs(1)
#define CS_LOW() mock_cs(0)
#define rcv_spi() mock_spi(0xff)
#define xmit_spi(b) mock_spi(b)
#define disk_access_start() ((void)0)
#define disk_access_finish() ((void)0)
#define init_spi() ((void)0)
#define on_disk_init() ((void)0)
#define dly_100us() ((void)0)
""",
}
HARNESS = r"""
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include "diskio.c"
static int selected, pos, reply, token, commands;
static uint32_t arg;
static int fail_token;
static unsigned payload;
void mock_cs(int high) {
    selected = !high; pos = 0; arg = 0; reply = 0;
}
uint8_t mock_spi(uint8_t b) {
    if (!selected) return 0xff;
    if (pos == 0 && b == 0xff) return 0xff;
    if (pos == 0) { assert(b == 0x51); commands++; pos++; return 0xff; }
    if (pos <= 4) { arg = (arg << 8) | b; pos++; return 0xff; }
    if (pos == 5) { pos++; return 0xff; }
    if (reply++ == 0) return 0;  /* CMD17 accepted */
    if (fail_token) return 0xff;
    if (reply == 2) { token = 0xfe; payload = 0; return token; }
    if (payload++ < 512) return (uint8_t)(arg ^ (arg >> 8) ^ (payload - 1));
    return 0xff; /* Original code skips CRC. */
}
int main(void) {
    uint8_t b = 0;
    CardType = CT_SD2 | CT_BLOCK; CachedSector = UINT32_MAX;
    assert(disk_readp(&b, 7, 0, 1) == RES_OK && b == 7);
    fail_token = 1;
    assert(disk_readp(&b, 8, 0, 1) == RES_ERROR);
    int n = commands;
    assert(disk_readp(&b, 8, 0, 1) == RES_OK && b == 7 && commands == n);
    puts("REPRODUCED: SDHC failed read cached stale data and subsequent read returned RES_OK");
    fail_token = 0; CardType = CT_SD2; CachedSector = UINT32_MAX;
    assert(disk_readp(&b, 2, 0, 1) == RES_OK && b == 4);
    assert(CachedSector == 1024);
    n = commands;
    assert(disk_readp(&b, 2, 0, 1) == RES_OK && commands == n + 1);
    n = commands;
    assert(disk_readp(&b, 1024, 0, 1) == RES_OK && b == 4 && commands == n);
    puts("REPRODUCED: SDSC cache key was byte address; false hit for unrelated LBA");
    puts("UPSTREAM REPRODUCTION PASS (two defects, host SPI stub only)");
    return 0;
}
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("diskio", type=Path)
    p.add_argument("--cc", default="cc")
    args = p.parse_args()
    source = args.diskio.read_bytes()
    if hashlib.sha256(source).hexdigest() != SHA256:
        p.error("upstream source hash mismatch")
    with tempfile.TemporaryDirectory(prefix="chr-r02-") as t:
        root = Path(t)
        (root / "diskio.c").write_bytes(source)
        for name, content in STUBS.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        (root / "harness.c").write_text(HARNESS, encoding="utf-8")
        subprocess.run([args.cc, "-std=c11", "-O0", "-I", t,
                        str(root / "harness.c"), "-o", str(root / "harness")],
                       check=True, timeout=30)
        subprocess.run([str(root / "harness")], check=True, timeout=5)


if __name__ == "__main__":
    main()
