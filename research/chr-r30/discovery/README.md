# R30 automatic directory discovery (standalone native fixture)
Uses R27 verified geometry and read callback ABI. Extends R28 directory guard to discover short directory entries directly from verified sectors, with a bound of 16 roots including the volume root, 16 clusters per chain, and 64 total visited clusters. Both FAT copies must agree byte-for-byte. End-of-directory stops entry scanning but not FAT-chain checking. No file contents read; fails closed on invalid cluster, repeated directory/cluster, mirror failure or capacity.

Nine deterministic synthetic cases run on host and on pinned SameBoy DMG-B (2) and CGB-E (517). Cases 0 and 6 positive; 1 cycle, 2 mirror mismatch, 3 free link, 4 shared cluster, 5 duplicate directory, 7 zero child, 8 queue overflow. Result rows: status, callback reads, deep-directory visit flags, invalid reads. No cartridge/serial writes attempted. All results identical across models. Native test supplies already verified synthetic geometry and direct fixture read callback; not integrated with R29 transport or evidence of physical card access.

Reproduce with GBDK archive SHA256 8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad:
```
cc -Wall -Wextra -Werror discover.c test.c -o hosttest
./hosttest
"$GBDK/bin/lcc" -Wl-b_DATA=0xc200 -Wl-m -o discover.gb discover.c test.c
python replay.py "$SAMEBOY_SO" discover.gb "$R29_NATIVE_REPLAY_PY"
```
R29 replay input is research/chr-r29/transport/native_replay.py at revision 6b374239ff0adfa13dac529b19c81c58d7f67e27, SHA checked by replay.py. Native fixture only, no ROM distributed. DATA C200–C755. Caller must independently verify geometry and ensure scratch buffers are distinct nonoverlapping 512-byte arrays.
