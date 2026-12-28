# PXR31.gb — stock-loaded UI preview, not GBOS

User requested a standalone .gb after spare card failures. Reuses R19 Pocket Milo-derived catalogue display and navigation; replaces entire hardware/filesystem provider with static sample directory entries (no ROM payloads, no live SD). Header ROM-only 32KiB, no SRAM, both checksums pass. SHA256 b6df144ac0b00971b5b5788b5e5b635c722174da00b49c5971436ad6e2ee4eed. SameBoy DMG-B/CGB-E observed 49 assertions each (223/218 frames), zero attempted cartridge or serial writes. No physical execution yet. Normal stock loading may replace last-game flash and synchronize previous save; user should maintain backups. Do not rename GBOS.GB or install as firmware. No launch from UI, no live listing, wireless, or box art.

Build with pinned GBDK from R30, recovered R17 header and generated native_assets.h via R19 prepare_assets.py and R15 art (see R30 SOURCE_PINS). From preview staging directory:
```
$GBDK/bin/lcc -DR19_FIXTURE -Wm-yc -Wm-yt0 -Wm-yo2 -Wm-ya0 -Wl-m -Wl-b_DATA=0xc200 -Wl-g_shadow_OAM=0xcc00 -o PXR31.gb catalogue_menu.c offline_catalogue.c
python test_preview.py "$SAMEBOY_SO"
```
Normal preview controls: D-pad navigation, A folder/info, B back, Start root. Owner Library delivery kept separate from repository source. No proprietary captures linked.