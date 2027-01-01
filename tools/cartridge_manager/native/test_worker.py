"""Exercise the exact generated wireless worker against the actual X7 firmware controller."""
import sys
from pathlib import Path
import tempfile
from integrate import generate, WORKER
import verify_upstream as upstream

def main(source):
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here.parent))
    from test_core import fake_rom
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        pinned = tmp/'pinned'
        upstream.stage(source, pinned)
        overlay = tmp/'overlay'
        worker = generate(source, overlay)[WORKER]
        begin = worker.rindex('static struct {', 0, worker.index('} _X7Wireless;'))
        end = worker.index('static int x7_wireless_arm(', begin)
        code = worker[begin:end]
        # No networking, no RTOS task. Retain the generated worker unchanged.
        wrapper = tmp/'harness.c'
        wrapper.write_text('''
#include <stddef.h>
#include <string.h>
#include "pixsel_x7.h"
#include "cf_x7.h"
#include "harness.h"
static int deleted;
static void vTaskDelete(void *arg) { (void)arg; deleted++; }
''' + code + '''
const char *deliver(uint32_t length, uint32_t crc, const uint8_t sha[32]) {
    strcpy(_X7Wireless.name, "Pixsel Test Game.gbc");
    _X7Wireless.state = 1;
    _X7Wireless.rom_size = length - 32768;
    _X7Wireless.save_size = 32768;
    _X7Wireless.crc = crc;
    memcpy(_X7Wireless.sha, sha, 32);
    x7_wireless_worker(NULL);
    if (deleted != 1 || _X7Wireless.state != 2) return "WORKER FAILED";
    return _X7Wireless.error;
}
''', encoding='utf8')
        stub = tmp/'harness.h'
        stub.write_text('#include <stdint.h>\nconst char *deliver(uint32_t, uint32_t, const uint8_t[32]);\n')
        directory = (overlay / WORKER).parent
        exe = tmp/'download'
        upstream.build_native(pinned, exe, call='deliver(payload_size, crc, sha)',
                              includes=[stub, directory/'pixsel_x7.h'],
                              extra_sources=[wrapper, directory/'pixsel_x7.c'])
        image, fat = upstream.fixtures(pinned)
        for mode in upstream.MODES:
            upstream.run_case(exe, image, fat, fake_rom(size_code=5), bytes(range(256))*128, mode)
        print('PASS. Generated X7 worker and actual controller. Simulated input, RTOS and card.')

if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
