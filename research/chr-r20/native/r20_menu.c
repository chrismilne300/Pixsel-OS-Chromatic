/* CHR-R20 emulator-only menu entry. Reuses R19 paired menu and read-only
 * sector fixtures unchanged. Poll VBlank; no retained interrupt-vector ABI. */
#include <gb/gb.h>
#include "r19_provider.h"
extern const R19Transport paired_fixture;
static void r20_poll_vblank(void) {
    while(LY_REG >= 144u) {}
    while(LY_REG < 144u) {}
}
#define main catalogue_menu_main
#define wait_vbl_done r20_poll_vblank
#include "catalogue_menu.c"
#undef wait_vbl_done
#undef main
void main(void) {
    r19_attach_test(&paired_fixture);
    catalogue_menu_main();
}
