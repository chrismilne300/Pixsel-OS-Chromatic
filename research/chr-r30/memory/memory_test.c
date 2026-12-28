/* Fixture-only; no cartridge driver calls. GBDK real sprites + VBlank DMA.
 * Original Pocket Milo font / hand art recovered by generate_art.py.
 */
#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include "art.h"
#define FRAME_COUNT 64u
#define DRIVER_BYTES 512u
#define RECEIPT_BYTES 2976u
volatile uint8_t __at(0xc000) reserved[DRIVER_BYTES];
volatile uint8_t __at(0xc7ff) pre_guard;
volatile uint8_t __at(0xc8a0) post_guard;
volatile uint8_t __at(0xd000) receipt[RECEIPT_BYTES];
volatile uint8_t static_pressure[1168u]; /* R28 full menu DATA size plus runtime overhead */
volatile uint8_t __at(0xc900) status[16];
void row(uint8_t y,const char *s) {
    uint8_t x=1, t;
    while(*s && x<19) {
        t=(*s==' ')?0:(uint8_t)(*s-'A'+1);
        set_bkg_tile_xy(x++,y,t);s++;
    }
}
static uint8_t pattern(uint16_t i){return (uint8_t)(i*37u+0x5bu);}
static void seed(void){
  uint16_t i;
  for(i=0;i<DRIVER_BYTES;i++) {
#ifdef NEG_DATA
    if(i>=0x100u&&i<0x120u)continue; /* leave known old runtime globals untouched */
#endif
    reserved[i]=pattern(i);
  }
  for(i=0;i<sizeof(static_pressure);i++) static_pressure[i]=pattern(i+31u);
  for(i=0;i<RECEIPT_BYTES;i++) receipt[i]=pattern(i+67u);
  pre_guard=0xA7; post_guard=0x7A;
}
static uint8_t check(void){
  uint16_t i;
  for(i=0;i<DRIVER_BYTES;i++) {
#ifdef NEG_DATA
    if(i>=0x100u&&i<0x120u)continue;
#endif
    if(reserved[i]!=pattern(i))return 1;
  }
  for(i=0;i<sizeof(static_pressure);i++)if(static_pressure[i]!=pattern(i+31u))return 2;
  for(i=0;i<RECEIPT_BYTES;i++)if(receipt[i]!=pattern(i+67u))return 3;
  if(pre_guard!=0xA7||post_guard!=0x7A)return 4;
  return 0;
}
void main(void){
  uint8_t i, frame, fault=0, x=8u;
  uint16_t c;
  uint16_t palette[4];
  DISPLAY_OFF;
  SPRITES_8x8;
  for(i=0;i<4u;i++)palette[i]=(uint16_t)milo_palette[i*2]|(uint16_t)milo_palette[i*2+1]<<8;
  set_bkg_palette(0,1,palette);set_sprite_palette(0,1,palette);
  set_bkg_data(0,27,milo_font);set_sprite_data(32,4,milo_hand);
  fill_bkg_rect(0,0,32,32,0);
  row(1,"PIXSEL OS");
  row(3,"MEMORY CHECK");
  row(5,"DRIVER CURSOR");
  row(8,"SPRITE DMA");
  row(11,"FIXTURE ONLY");
  /* Sprite system must not touch the driver workspace after the seed. */
  seed();
  status[0]=0; status[1]=0; status[2]=0; status[3]=0;
  ENABLE_OAM_DMA;
  SHOW_BKG; SHOW_SPRITES; DISPLAY_ON;
  for(frame=0;frame<FRAME_COUNT;frame++){
    /* Update all 160 bytes of shadow OAM through the normal GBDK calls. */
    for(i=0;i<40u;i++){
      set_sprite_tile(i,(uint8_t)(32u+(i&3u)));
      set_sprite_prop(i,0);
      if(i<4u)move_sprite(i,x+(i&1u)*8u,112u+(i>>1u)*8u);
      else move_sprite(i,0,0);
    }
    x=(uint8_t)(8u+frame);
    wait_vbl_done();
    c=check();
    if(c&&!fault)fault=(uint8_t)c;
    status[1]=frame+1u;
    status[2]=fault;
  }
  row(14,fault?"CONFLICT":"PASS");
  status[3]=_shadow_OAM_base;
  status[0]=0x30;
  while(1)wait_vbl_done();
}
