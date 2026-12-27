# CHR-R15 — Pocket Milo native interface recovery

Source: owner-authorized My Little Pocket Milo UI07Y archive
`My_Little_Pocket_Milo_UI07Y_Source_and_SameBoy.zip`, 8,842,022 bytes,
SHA-256 `951a8684e5070cdf6a53d877436c79cc82ae94f3827d1e136e8327d104c31975`,
Owner-provided archived source, verified against its manifest. User explicitly requested reuse of their own project.
Private/internal Pixsel Studios reuse only; no standalone public license inferred.
GitHub My-Little-Pocket-Milo main tip e6a87901e30eaa5e20aaf68054ba62639914ea0b
was logo-reference-only (initial + logo-reference commits); full development recovered
from this exact archive instead of reinventing it.

## Recovered qualified asset
* ROM member `checkpoints/UI07Y/Milo_UI07Y_EXPERIMENTAL.gbc`, 262144 bytes, SHA256
  `364d4152acd019a2c2163bd57927479799d9ed4847b4b529c367b1544401dc5a`.
  Matches archive MANIFEST and UI07Y SHA256SUMS. Archived SameBoy results.json gives
  102 PASS / 102 groups; this is historical evidence, not a new full-suite run.
* Exact native glyph/control tiles A0–FF in VRAM bank 1, addresses 8A00–8FFF,
  ROM offset B9A2–BFA1 inclusive. 96×16 bytes in Game Boy 2bpp format, SHA256
  `4da1f1b32b31b7b4adc69135705a9ccd8f36828d8e0805b22f728daeaa7bb31c`.
  The full Milo ROM is **not** a CHR-R15 deliverable. Only the discrete
  1536-byte interface tile asset is reused.
* A0 blank; character mapping directly reused from original sources:
  `checkpoints/UI07K/build_ui07k.py` SHA256
  `40274fc3d0507f466c5cd5642baba794c2d5caf18911e16ae97c19b923f6303d` and
  `checkpoints/UI07O/build_home.py` SHA256
  `ae369e7947cf7e360b437cbc4431e39aa47a703a0e5807592685c13b87429b4a`.
  Both match archive MANIFEST. Exact character map:
  A1+ index of each character in WAITNGFORPHBCDELMSUVYKX0123456789/?;
  space A0, J C4, Q C5, Z C6, hyphen C7, caret C8, underscore C9, < CA, > CB,
  lowercase a–z at CC–E5. 70 mapped glyphs. Foreground color index 0 and
  background index 3 (each plane equal). Normal BGP E4 grayscale requires an
  inversion (both bitplanes XOR FF) for black foreground / white background.
* F0 right-pointing cursor; F1/F2/F3/F4/F5/F6/F7/F8 rounded frame pieces
  (top-left, top, top-right, left, right, bottom-left, bottom, bottom-right).
  F9–FC form one original 2×2 button, FD/FA/FE/FF form another original 2×2
  button per source's Save/Cancel row assembly. Not all pieces need appear
  in the tiny Pixsel OS UI.
* Do not transplant Milo's cartridge mapper, save storage, serial/IR,
  startup routines or other whole-game code. UI07Y uses MBC5 + 128KiB
  battery RAM; the R15 standalone diagnostic should be 32KiB ROM-only and
  exclusively use permitted internal memory/registers. Native 2bpp
  art is data, not unsafe device commands.

## Fresh validation
The UI07Y source archive was reacquired, checked, and the original unmodified
Milo ROM executed in the existing locally qualified SameBoy v1.0.5 from R14
(commit ea667ad79aa28409f034b1fd6da7304e1844750d, shared library SHA256
dca4b1d6e8dd7180317ef0e21e7bdc428ac68d916cdedad2827111aaedd84879).
Original minimal bootstrap (owner test's A=11, not a retail boot ROM);
340 frames, LCDC=93 home, Start press then 40 frames and LCDC=99 native Main.
Fresh VRAM bank 1 read exactly equals the ROM interval. Each glyph's 2bpp
indices inspected (0 and 3 only). A glyph example: hex
efefd7d7d7d7bbbb83837d7d7d7dffff; 16 foreground pixels, 48 background pixels.
This does not test Chromatic hardware or Kaico transport.

Reproduce 1536 bytes without executing vendor code or requiring SameBoy:
`python extract_milo_tiles.py /path/to/owner/UI07Y.zip out`
Then version `out/milo_tiles_A0_FF.hex` (96 lines, each one raw 16-byte tile).
A fresh emulator comparison can be reproduced with
`python verify_milo_vram.py /path/to/libsameboy.so /path/to/authorized/Milo_UI07Y_EXPERIMENTAL.gbc out`
(replace library path with the real libsameboy.so path).
`verification.txt` contains the actual run's measured output.
Both output scripts only read host files/operate emulator RAM.
