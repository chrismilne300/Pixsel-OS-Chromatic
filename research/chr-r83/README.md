# CHR-R83 — offline shared I2C transaction-policy review

No device access, compiler, new firmware or programming authorization. R82
proved direct QSPI/PSRAM boundary isolation in the compiled identity candidate;
the retained native UART/audio/PMIC route is treated separately here.

## Provenance and reproducibility

Recovered three files from exact pinned ModRetro commit
`a01aa375147943cbcd4a41f41585220d55e0c28a`; matched Git blob SHA-1 and
size against BOTH stock and reference fork manifests. Fourth file,
aud_system_top_8_16.sv, recovered in R73, also verified. These four files
are identical in the two target manifests. The R76 patch did not edit them.
See JSON for source hashes. Source files not duplicated in this research
commit: exact original paths are esp32t/src/rtl/BSP/{filename}.
Use `python audit_pmic.py /path/to/BSP /path/to/Build-Manifest-R04.json /path/to/BSP/aud_system_top_8_16.sv`.
Two runs produce identical output.

## Source audit

The 16-state native polling controller prepares fixed slave and register
addresses. Codec-only initialization writes ROM-sourced configuration to
the codec I2C slave, not the PMIC; the shared I2C multiplexer selects
initialization until the init-done signal. The poller starts after the
board-version sampling window and codec initialization. The MCU's UART
system_control[0] is wired as software_mute; the only reference to that
input in the polling logic is a branch choosing one of two codec data
values for a single codec register. It does not choose a PMIC register,
PMIC write data, or state transition. Thus R82's conservative route to
SCL/SDA is consistent with intended audio-mute traffic, not an unrestricted
PMIC write interface at source level.

The stock PMIC loop reads system-status, fault, input-limit and charge
telemetry; prepares only the fixed timer/safety-configuration and
charge-policy register writes. It chooses charge policy from the board
version and the signed temperature value, validity and sample age.
Register readback is stored only as telemetry, not used as policy input.
On a failed temperature transaction the source selects the conservative
cold branch, marks the sample invalid and does not consume stale receive
data. Launch handling rechecks sample age. The Python policy truth table
independently validates 4,096 combinations of sensor flag, validity, age
boundary and all 256 signed temperature-byte values, plus 512 completed
read/error cases; 4,608/4,608 model cases pass. This is a pure policy model
paired with exact-source assertions, **not Verilog RTL simulation or a
proof of actual timing**. No change to the stock charging configuration.

The shared I2C engine snapshots selected direction, slave address,
register and payload in IDLE. Its existing NACK path reports an error
and enters STOP; a transaction timeout reports an error and returns to
IDLE. Neither demonstrates recovery of a physically stuck bus. Codec
initialization advances after BUSY deasserts without a separate
transaction_error input; a failed init write is not independently
read-back qualified. PMIC write failures are retried in subsequent native
polling passes; telemetry readback is not a gate on future policy. The
board-version strap determines whether a sensor is expected, but its
actual voltage and sensor population on Chris's exact late hardware remain
unverified. Stock source has a legacy branch for no sensor; we cannot use
the owner's approximate model year as proof of the actual strap value.
The shared I2C pad electrical behavior is not proved by digital inspection:
physical pullups/translation, external contention and a stuck slave remain
outside this audit.

## Decision

One narrower question resolved: native UART mute does not directly set
charger-register addresses or write values in the pinned controller.
Residual risk is external shared-bus behavior, actual sampled strap/sensor
and actual timing/recovery, not evidence that ordinary mute commands
alter the charger policy. Do not infer complete electrical safety from
source equality or from policy-model checks. No proposed change, no
device command, no further repeated stock scan. R81 JTAG clock/revision and
status semantics, volatile-write and differing-SRAM recovery remain
unresolved; CHR-USB03–08 locked. Next meaningful work: qualify native
I2C transaction behavior in a real HDL simulator or isolated hardware
fixture and seek exact-device configuration/recovery evidence.
