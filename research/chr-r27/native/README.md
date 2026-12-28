# CHR-R27 native catalogue and paired sector bridge (synthetic only)

Reuses unchanged R17 catalogue C, prepared Petit FatFs (directory-only) and R26 synthetic metadata generator; no alternative filesystem parser. Both test variants execute catalogue and lower bridge as compiled SM83 native code in SameBoy. The transport variant invokes the exact recovered R25 repaired caller at 0x0E5F in the same emulator CPU session by a temporary fetch overlay; its command packet selects the actual fixture sector. The synthetic transport still resets cursor and mode independently for each raw request: no physical initialization, continuity, CRC/trailer framing or stock cartridge protocol qualification.

## Qualification

- Pinned official GBDK 4.4.0 archive SHA256 8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad; lcc 2.0 2025/05/19, SDCC SM83 4.5.1 #15267. Downloaded from official GitHub release and verified.
- SameBoy library SHA256 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c. Direct variant DMG-B enum 2. No commercial ROM/firmware binary is included or emitted for hardware.
- R17 C SHA256 4e070542aeed760d08fd1dd8664acc069674388f1fb790774ed0a466c032d849 (header 78605585de6ba1b9de68db6d3004d542eefbd60bd49cee62882fe0fae9c80dc0), prior adapted PFF source b091dfd30cc123013514cad6cfed9bb9eb22e32e532da5818f1752a55629a1e5, config 45b7c1e28e22afd35d92f759b21cc6615c565f0aac4b3b2b0c10d61ce1c7fce6. R26 fixture.py SHA256 5fad0fb07020402bc5ae0a00b1f3a622b84877805555eaf605ef1ba2675772bc.

## Design and boundary

For each PFF partial sector request, check logical bounds, non-null destination, full offset/count range, immutable fixture sector allowlist and reservation of two raw calls. Clear/poison private 512-byte WRAM workspace before each raw call; require zero native transport status and compare the whole buffer against independent sparse ROM reference (all 512 bytes, including all intervening zeros). Both reads must match exactly before any requested bytes are copied to PFF. Full equality implies synthetic paired identity; no claim of physical CRC. Poisoning aids incomplete-copy detection but cannot alone prove full CPU writes when an expected byte happens to equal poison; the exact overlay copy audit separately proves all writes. No cache. Budget 1024 raw reads total per fresh session (512 pairs maximum). Sticky failure persists across page calls and only an explicit new synthetic session clears it. R17 continues scan-to-EOF before setting valid; error handling zeros entire page. No directory payload reads, file writes, cartridge writes, seek or Bluetooth deployment.

## Linker map

Overlay image internal-only SHA256 2437c45648da0682437a4581ee70c10e7bf9d48ca09875e3a422b3a0800b8a27. _CODE 1200–50AE, _HOME 50AF–52AA, GSINIT/GSFINAL after; _DATA C100–C3C5 (710 B); 512-byte buffer C11E–C31D (verified all 756 driver destinations). Cursor C001–C005 reserved for fixture; case C020, mode C021. **GBDK shadow OAM C000 aliases cursor and case/mode**, so this is intentionally displayless/interrupt-disabled with no sprite/OAM feature: independent relocation/resource qualification is required before a UI or physical execution. Absolute receipt D000–D01F and 23-record reservation D020–DB9F; minimum observed overlay SP DEEF, above record area. Direct fixture sampled minimum DEF6 (not exhaustive trace). 32 KiB mapper-0 research executable only, not an approved overlay for physical firmware.

## Actual evidence

Direct native fixture (not R25 transport) executed 26 assertions and 23 page records, including cyclic FAT rejection after 1024 raw fetches / 512 pairs; 44,318,720 run-call upper bound. Four injected synthetic failures zero page output and block additional reads until fresh session. Direct fixture internal SHA256 c5be69e3e69c883477d920182de62c603cfe5c3d0f61e82d325eb2c6ba74a0a5. Overlay execution independently obtained 22 pages, 25 native assertions, 756 actual recovered-caller transactions, 374 valid pairs, 17,921,536 run calls on DMG-B, no effective cartridge writes or native cart writes. All 22 parsed page records between native direct and actual R25 overlay match completely. Root, nested GB/NESTED, MBR, pagination and directory mutations (MILO.GBC size 262144, POCKET.GB and PIXSEL.GB), late TX/RX/token/corrupt-payload faults and fresh session recovery verified. Faults are artificial fixtures, not observed hardware failures. See transport receipts for exact CPU traces, including matching CGB-E run.

## Reproduce

Stage source prerequisites per R26 README and pins. Generate R17 prepared PFF tree with exact prepare_fixture.py, then run (directories absolute):

    sh build.sh GBDK_ROOT R26_CATALOGUE_DIR R17_NATIVE_DIR R27_TRANSPORT_DIR
    python run_direct.py OWNER.zip libsameboy.so R25_PRIOR_ROOT R26_CPU_DIR build/direct.gb > direct.raw
    python verify_direct.py direct.raw > direct-summary.json

Run actual overlay with transport agent's run_integration.py, specifying build/overlay.gb and generated build/fixture.json. No external devices needed. Direct and integration raw receipts include emulator-generated native page records, not hardcoded text. Receipt valid fields are D000–D00F; D010–D01F intentionally uninitialized reserved padding. Direct run_direct.py audits cartridge writes (blocks any and asserts zero attempts), and samples stack pointer only; actual overlay harness separately audits individual transaction writes and SP. Native output is WRAM receipts only, not a user-facing video demo.

No hardware or device writes authorized. The exact reference check rejects unknown physical sectors by design; it is not a general-purpose live SD diagnostic. Native storage relocation, complete initialized hardware transport, real CRC/framing and original recovery remain open before any physical read-only listing.
