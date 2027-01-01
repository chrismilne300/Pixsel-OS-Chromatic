"""Research-only, exact-source CRC datapath factoring; no build/programming."""
import argparse
import hashlib
from pathlib import Path


UPSTREAM = "f38b41dc689741e7a51eb4917077999e754c0600"
INPUT_PATH = "fpga/esp32t/src/rtl/BSP/cart_xs.v"
INPUT_BLOB = "784070c23e645e7fd9861866c8f365ac2cd44a00"
INPUT_SHA256 = "6b380a0abc69abbc1933e81c7104f767bf1ab5173813759718a16e03bce3d5ad"
ANCHOR = b"    wire [31:0] c_crc_next = crc32_byte(c_crc, ring_q);\n"
ADDITION = (
    b"\n"
    b"    // CHR-R96 research: same operation CRC, with the byte selected before the CRC network.\n"
    b"    // The independent ring verifier remains unchanged.\n"
    b"    wire [7:0] op_crc_byte = (st == S_FRDATA) ? sp_in : x_bus_q;\n"
    b"    wire [31:0] op_crc_next = crc32_byte(crc, op_crc_byte);\n"
)
OLD_SPI = b"crc32_byte(crc, sp_in)"
OLD_BUS = b"crc32_byte(crc, x_bus_q)"
NEW = b"op_crc_next"


def digest(b):
    return hashlib.sha256(b).hexdigest()


def blob_digest(b):
    return hashlib.sha1(b"blob " + str(len(b)).encode("ascii") + b"\0" + b).hexdigest()


def generate(original):
    if digest(original) != INPUT_SHA256 or blob_digest(original) != INPUT_BLOB:
        raise ValueError("Source does not match the pinned upstream cart_xs.v")
    for token, expected in ((ANCHOR, 1), (OLD_SPI, 1), (OLD_BUS, 2), (NEW, 0)):
        if original.count(token) != expected:
            raise ValueError("Unexpected exact edit count")
    modified = original.replace(ANCHOR, ANCHOR + ADDITION, 1)
    modified = modified.replace(OLD_SPI, NEW, 1).replace(OLD_BUS, NEW, 2)
    # Exactly one independent ring CRC remains and all three operation calls
    # now reference the one combinational wire. No guards/states are touched.
    if modified.count(ANCHOR) != 1 or modified.count(NEW) != 4:
        raise ValueError("Unexpected replacement count")
    return modified


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    original = args.original.resolve(strict=True)
    output = args.output.resolve()
    if original == output:
        raise ValueError("Input may not be modified")
    data = generate(original.read_bytes())
    # Exclusive creation: never overwrite an existing file.
    with output.open("xb") as file:
        file.write(data)
    print("Research-only candidate; not built or hardware-qualified.")
    print("Original SHA256:", INPUT_SHA256)
    print("Candidate SHA256:", digest(data))


if __name__ == "__main__":
    main()
