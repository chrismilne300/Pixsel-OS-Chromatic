#!/usr/bin/env python3
"""Create a source overlay for the Shiny Relay X7 wireless download worker.
Only writes to a fresh output directory. Never invokes a programmer or touches a device.
"""
from hashlib import sha256
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
CF = 'mcu/components/nw/cartflash/'
WORKER = CF + 'cf_dev.c'
BUILD = 'mcu/components/nw/CMakeLists.txt'
PINS = {
    WORKER: 'dc865d5afd1d66af8637e04e39cd1b725274c7905ada05c9d5ae845ad38f3fcf',
    BUILD: 'eb157d2c16ce00e65423f966216c1df07f6aae4ff9de11a8172d85a1492d5432',
}
CALL = """    _X7Wireless.error = X7_Save(_X7Wireless.name, _X7Wireless.rom_size,
                               _X7Wireless.save_size, _X7Wireless.save_only,
                               _X7Wireless.crc, _X7Wireless.sha);"""
NEW = """    /* Pixsel validates paired transfers before starting the X7 bridge.
     * Standalone file handling stays with the original receiver. */
    if (_X7Wireless.save_size && !_X7Wireless.save_only) {
        _X7Wireless.error = pixsel_x7_install(_X7Wireless.name, _X7Wireless.rom_size,
                                             _X7Wireless.save_size, _X7Wireless.crc,
                                             _X7Wireless.sha);
    } else {
""" + '\n'.join('    ' + line for line in CALL.splitlines()) + """
    }"""

def replace_once(s, old, new):
    if s.count(old) != 1:
        raise ValueError('Unexpected source layout.')
    return s.replace(old, new)

def generate(source, destination):
    files = {}
    for name, expected in PINS.items():
        data = (source / name).read_bytes().replace(b'\r\n', b'\n')
        if sha256(data).hexdigest() != expected:
            raise ValueError('Check Shiny Relay f38b41d input: ' + name)
        files[name] = data.decode('utf8')
    include = '#include "cf_x7.h"'
    files[WORKER] = replace_once(files[WORKER], include, include+'\n#include "pixsel_x7.h"')
    files[WORKER] = replace_once(files[WORKER], CALL, NEW)
    unit = '"cartflash/cf_x7.c"'
    files[BUILD] = replace_once(files[BUILD], unit, unit+' "cartflash/pixsel_x7.c"')
    for filename in ('pixsel_x7.c', 'pixsel_x7.h'):
        files[CF + filename] = (HERE / filename).read_text(encoding='utf8')
    if destination.resolve().is_relative_to(source.resolve()):
        raise ValueError('Use a new folder outside the source tree.')
    destination.mkdir(parents=True, exist_ok=False)
    for path, value in files.items():
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as f:
            f.write(value.encode('utf8'))
    return files

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('shinyrelay', type=Path)
    cli.add_argument('output', type=Path)
    a = cli.parse_args()
    for path in generate(a.shinyrelay, a.output):
        print(path)
