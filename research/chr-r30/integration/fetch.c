#include <stdint.h>
/* Emulation-only gates; no real cartridge transport. */
uint8_t r27_fetch(uint32_t lba,uint8_t *dest) __sdcccall(0) __naked {
  lba;dest;
  __asm
  di
  ld hl,#1
  push hl
  ldhl sp,#8
  ld a,(hl+)
  ld h,(hl)
  ld l,a
  push hl
  ldhl sp,#8
  ld a,(hl+)
  ld h,(hl)
  ld l,a
  push hl
  ldhl sp,#8
  ld a,(hl+)
  ld h,(hl)
  ld l,a
  push hl
  call #0x7200
  add sp,#8
  ei
  ret
  __endasm;
}
uint8_t r30_close(void) __sdcccall(0) __naked {
 __asm
 di
 call #0x7220
 ei
 ret
 __endasm;
}
