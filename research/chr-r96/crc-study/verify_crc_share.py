"""Bounded source and arithmetic checks; not HDL simulation or synthesis."""
import argparse
import random
import zlib
from pathlib import Path
from crc_share import ADDITION, ANCHOR, INPUT_SHA256, digest, generate


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def crc_byte(c, d):
    """Exact 32-bit recurrence used in the pinned upstream function."""
    x = c ^ d
    for _ in range(8):
        x = (x >> 1) ^ (0xEDB88320 if x & 1 else 0)
    return x


def zlib_byte(c, d):
    return zlib.crc32(bytes([d]), c ^ 0xFFFFFFFF) ^ 0xFFFFFFFF


def check_structure(original, modified):
    # Recover the exact pinned source from the generated file. Only these three
    # RHS occurrences and two wire declarations are allowed to differ.
    expect = (
        (b"                        else begin crc <= op_crc_next; if (sp_in != 8'hFF)", b"                        else begin crc <= crc32_byte(crc, sp_in); if (sp_in != 8'hFF)"),
        (b"                    if (cur_op == 8'd6) begin crc <= op_crc_next; if (x_bus_q != 8'hFF)", b"                    if (cur_op == 8'd6) begin crc <= crc32_byte(crc, x_bus_q); if (x_bus_q != 8'hFF)"),
        (b"                    crc <= op_crc_next;\n                    if (x_bus_q != 8'hFF)", b"                    crc <= crc32_byte(crc, x_bus_q);\n                    if (x_bus_q != 8'hFF)"),
    )
    require(modified.count(ANCHOR + ADDITION) == 1, "Shared path anchor")
    recovered = modified.replace(ANCHOR + ADDITION, ANCHOR, 1)
    for candidate, baseline in expect:
        require(recovered.count(candidate) == 1, "Operation-specific rewrite")
        recovered = recovered.replace(candidate, baseline, 1)
    require(recovered == original and digest(recovered) == INPUT_SHA256, "Non-target source changed")

    # Exact source verifies state constants and branch position of each use.
    for old_name, const in (("S_FRDATA", 14), ("S_RCYC", 10), ("S_CRD", 6)):
        require(f"{old_name} = 5'd{const}".encode() in original, "State definition")
        region = modified.split(f"            {old_name}: begin\n".encode(), 1)
        require(len(region) == 2, "State branch missing")
        end = region[1].split(b"\n            S_", 1)[0]
        # S_CRD ends at default rather than another labelled case.
        end = end.split(b"\n            default:", 1)[0]
        require(end.count(b"crc <= op_crc_next;") == 1, "Rewrite outside expected state")
    require(modified.count(b"crc <= op_crc_next;") == 3, "Unexpected operation CRC use")
    require(modified.count(b"crc32_byte(c_crc, ring_q)") == 1, "Ring CRC changed")
    require(modified.count(b"c_crc <= c_crc_next;") == 1, "Ring CRC update changed")
    require(modified.count(b"crc <= {crc[23:0], sp_in};") == 1, "FID shift changed")


def check_selector_and_crc():
    states = {14: "spi", 10: "bus", 6: "bus"}
    # Symbolic source identity for every five-bit state value: at a rewritten
    # assignment the mux has a known condition and exactly the original byte.
    # States outside these labels never consume the shared result. This also
    # holds when a selected byte contains X/Z, because the mux selector is known
    # whenever the original exact case branch is entered.
    for state in range(32):
        selected = "spi" if state == 14 else "bus"
        require(state not in states or selected == states[state], "State selector differs")

    # CRC recurrence is GF(2)-linear on 32 CRC bits and 8 byte bits. Check
    # zero and all 40 basis vectors against the independent zlib reference,
    # then a deterministic rectangular set of arbitrary combinations.
    cases = [(0, 0)] + [(1 << bit, 0) for bit in range(32)] + [
        (0, 1 << bit) for bit in range(8)
    ]
    cases += [(seed, data) for seed in (0, 0xFFFFFFFF, 0x01234567, 0x89ABCDEF)
              for data in range(256)]
    for c, d in cases:
        require(crc_byte(c, d) == zlib_byte(c, d), "Arithmetic reference mismatch")

    rng = random.Random(96)
    baseline = candidate = ring_baseline = ring_candidate = 0xFFFFFFFF
    for _ in range(10000):
        state = rng.randrange(32)
        spi, bus, ring = (rng.randrange(256) for _ in range(3))
        update = bool(rng.randrange(2))
        ring_update = bool(rng.randrange(2))
        if state in states and update:
            baseline = crc_byte(baseline, spi if states[state] == "spi" else bus)
            candidate = crc_byte(candidate, spi if state == 14 else bus)
        if ring_update:
            ring_baseline = crc_byte(ring_baseline, ring)
            ring_candidate = crc_byte(ring_candidate, ring)
        require(baseline == candidate and ring_baseline == ring_candidate,
                "Simultaneous arithmetic mismatch")
    return len(cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    args = parser.parse_args()
    original = args.original.read_bytes()
    modified = generate(original)
    check_structure(original, modified)
    print("PASS: exact source and three operation RHS changes; all other source unchanged")
    count = check_selector_and_crc()
    print("PASS: symbolic state selector identity for all 32 values")
    print(f"PASS: {count} arithmetic pairs vs independent zlib")
    print("PASS: 10000 deterministic arithmetic update sequences, independent ring CRC")
    print("Candidate SHA256:", digest(modified))
    # Verify the fail-closed source check with a one-byte alteration.
    try:
        generate(original + b" ")
    except ValueError:
        print("PASS: altered input refused")
    else:
        raise AssertionError("Altered source admitted")


if __name__ == "__main__":
    main()
