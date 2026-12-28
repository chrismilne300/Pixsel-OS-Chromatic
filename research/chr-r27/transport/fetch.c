/* Fixture-only ABI adapter. Not an initialized physical transport. */
#include <stdint.h>
uint8_t r27_fetch(uint32_t lba,uint8_t *dest) __sdcccall(0) __naked
{
    (void)lba; (void)dest;
    __asm
        di
        ld hl,#0xc001
        ld a,#0xff
        ld (hl+),a
        ld (hl+),a
        ld (hl+),a
        ld (hl+),a
        xor a,a
        ld (hl),a
        ; prefix above explicitly resets each isolated synthetic transaction.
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
        ; Original caller frame: LBA low, high, destination, count.
        call #0x0e5f
        add sp,#8
        ; old SDCC ABI returns uint8 in E; preserve raw E status.
        ret
    __endasm;
}
