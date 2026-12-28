# R27 actual CPU transport overlay (fixture only)

The native GBDK C parser calls `r27_fetch`, an explicit old SM83 SDCC ABI adapter. SDCC 4.5.1 build #15267 `-S` confirmed incoming old-ABI stack values and 8-bit result E. The adapter disables interrupts, resets C001-C005 to an isolated synthetic backend state, pushes a one-sector count, destination and LE LBA, executes CALL 0E5F, cleans 8 bytes of caller arguments and returns E unchanged. No helper bytes are replaced in the archived image. The emulator's read callback exposes the exact R26 built R25 overlay only when executing inside that explicit call. The native ROM itself contains only the newly built C fixture and adapter, **not** the archived firmware. The parser and adapter execute in one uninterrupted emulator instance; each raw sector transfer remains independent by design.

The native linked code starts at 1200, native DATA at C100. GBDK startup shadow OAM occupies C000-C09F, therefore overlaps cursor and case bytes in this test. The fixture disables interrupts, has no display/OAM routines and deliberately reuses otherwise dormant shadow OAM; a real graphical integration must address that ownership conflict. The physical address mapping, full initialization and live CMD18 stop/reset lifecycle are not qualified. Synthetic reset must not be copied to a live active stream.

Python runner reuses exact R26 `cpu_provider.py` with pinned prior inputs. Every actual packet decodes an LBA; source fixture is selected by that decoded value. Driver WRAM writes are allowed only in sector destination, cursor C001-C005, or bounded downward stack. All driver cart writes and all native cartridge writes are trapped and blocked. No write goes to a cartridge, device or firmware storage.

To reproduce wrapper regression using GBDK 4.4.0, original owner archive and prior pinned source paths:

```sh
lcc -Wl-b_CODE=0x1200 -Wl-b_DATA=0xc100 -Wl-m -Wl-j -o wrapper_test.gb wrapper_test.c fetch.c
PYTHONPATH=/path/to/r26/cpu python run_wrapper.py wrapper_test.gb OWNER.zip libsameboy.so PRIOR_ROOT > wrapper.raw
```

Use native R27 build output (internal only) and fixture JSON produced by its generator:

```sh
PYTHONPATH=/path/to/r26/cpu python run_integration.py overlay.gb fixture.json OWNER.zip libsameboy.so PRIOR_ROOT 2 > native.raw
PYTHONPATH=/path/to/r26/cpu python run_integration.py overlay.gb fixture.json OWNER.zip libsameboy.so PRIOR_ROOT 517 > native_cgb.raw
```

Do not use Python optimization. Header/record raw hex logging was added after the first DMG-B run; original first receipt stored decoded pages and verification. SameBoy may append a notice after JSON; parse first JSON object. Receipts describe actual execution in the emulator, not physical Kaico behavior. No native test ROM should be published or offered for hardware testing because the stock overlay and synthetic source are externally supplied by emulator callbacks.
