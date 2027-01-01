"""CHR-R94 model-only session orchestration for the R93 catalogue.

Injected bridge only. No serial open, firmware installation, or live CLI.
A future live route needs an independently qualified reference and exit policy.
"""
from pathlib import Path
import struct

from core import digest
import readonly

SRAM_SIZE = 131072


class ReadBridge:
    """Narrow the upstream SD adapter to initialization and read commands."""
    def __init__(self, bridge):
        if getattr(bridge, "write_capable", None) is not False or bridge.uncertain:
            raise ValueError("Confirmed read-only bridge required")
        self._bridge = bridge

    @property
    def uncertain(self):
        return self._bridge.uncertain

    def rpc(self, op, body=b""):
        if (op in (1, 3) and body == b"" or
                op == 2 and len(body) == 2 and int.from_bytes(body, "little") < 256 or
                op == 4 and len(body) == 6 and body[0] in (0, 8, 9, 10, 17, 41, 55, 58)):
            return self._bridge.rpc(op, body)
        raise ValueError("Read-only transport refused operation")


def run(backend, fat, bridge, reference: bytes, output, *, rom_path=None):
    """Return verified catalogue or ROM/save bytes only after confirmed exit.

    This is a fixture/test entry point, not a hardware tool. The reference must
    be a previously independently established exact full SRAM capture, never
    fabricated from the current session. On error no automatic exit/retry is
    requested; physical timeout/recovery behaviour is not established.
    """
    if type(reference) is not bytes or len(reference) != SRAM_SIZE:
        raise ValueError("Independent full 128 KiB SRAM reference required")
    wire = ReadBridge(bridge)
    output = Path(output)
    output.mkdir(mode=0o700, exist_ok=False)
    sd = backend.SD(wire)
    # Upstream already supports generic captures; the independent full-byte
    # reference is a stricter alternative to its game-specific heuristic.
    receipt = sd.backup_save(output, pokemon=False)
    if sd.backup != reference:
        raise ValueError("SRAM differs from independent reference; no SD init")
    identity = sd.initialize()
    data = (readonly.catalogue(fat, sd) if rom_path is None
            else readonly.capture(fat, sd, rom_path))
    # Preserve the third read even on mismatch, then stop without exit.
    blocks = []
    for sector in range(256):
        block = wire.rpc(2, struct.pack("<H", sector))
        if len(block) != 512:
            raise ValueError("Short final SRAM capture")
        blocks.append(block)
    after = b"".join(blocks)
    backend.durable(output / "everdrive-save-memory-after.bin", after)
    if after != reference:
        raise ValueError("SRAM changed; do not request bridge exit")
    bridge.close()
    return data, dict(reference_sha256=digest(reference),
                      after_sha256=digest(after), card=identity,
                      first_capture=receipt, exit_confirmed=True,
                      scope="injected bridge model; not physical qualification")
