/* Fixture only: exact R19 catalogue UI + R27 native paired provider.
 * Reserve full C000–C1FF; two fixture selector bytes owned by R27.
 * No physical transport; neither this nor the standalone memory test is a deployable ROM.
 */
#include <gb/cgb.h>
#include <gb/gb.h>
#include <stdint.h>
#include "native_bridge.h"
#define main inherited_catalogue_main
#include "catalogue_menu.c"
#undef main
volatile uint8_t __at(0xc000) reserved[512];
volatile uint8_t __at(0xcbff) pre_guard;
volatile uint8_t __at(0xcca0) post_guard;
void main(void){
  uint16_t i;
  uint16_t palette[4]={0x7fff,0x56b5,0x294a,0};
  DISPLAY_OFF;
  set_bkg_palette(0,1,palette);set_sprite_palette(0,1,palette);
  for(i=0;i<512u;i++)if(i!=0x20u&&i!=0x21u)reserved[i]=(uint8_t)(i*37u+0x5bu);
  for(i=0x125u;i<0x129u;i++)reserved[i]=0xff;
  reserved[0x129]=0;reserved[0x1f0]=0;reserved[0x1f1]=0;reserved[0x1f2]=0;
  pre_guard=0xa7;post_guard=0x7a;
  for(i=0;i<40u;i++){
    set_sprite_tile((uint8_t)i,(uint8_t)(240u+(i&3u)));
    set_sprite_prop((uint8_t)i,0);
    move_sprite((uint8_t)i,0,0);
  }
  ENABLE_OAM_DMA;
  r27_session(1,1);
  inherited_catalogue_main();
}
