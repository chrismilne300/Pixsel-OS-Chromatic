/* Fixture-only native integration of the separately tested R19 paired-sector provider. */
#include "r19_provider.h"
extern const R19Transport paired_fixture;
#define main catalogue_menu_main
#include "../catalogue_menu.c"
#undef main
void main(void){
    r19_attach_test(&paired_fixture);
    catalogue_menu_main();
}
