/* R21 fixture-only selector + existing native catalogue, no new parser or assets. */
#include <gb/gb.h>
#include "r21_gate.h"
static void poll_vblank(void){
 while(LY_REG>=144u){}
 while(LY_REG<144u){}
}
#define main inherited_menu_main
#define wait_vbl_done poll_vblank
#define r17_catalogue_page r21_gate_page
#include "catalogue_menu.c"
#undef r17_catalogue_page
#undef wait_vbl_done
#undef main
static uint8_t case_index,stage;
static const char *const cases_text[]={"LIVE UNBOUND","GOOD FIXTURE","PAIR DRIFT","WRONG REFERENCE","READ REJECTED","IDENTITY CHANGED","LATE READ FAIL"};
static const char *const status_text[]={"NOT RUN","LIVE UNBOUND","PAIR FAILED","REF FAILED","CATALOGUE FAIL","VERIFIED FIXTURE"};
static void observer(void){
 volatile uint8_t *p=(volatile uint8_t *)0xd080u;R21Receipt a;uint8_t i;
 r21_receipt(&a);p[0]=0;p[1]=stage;p[2]=case_index;p[3]=a.status;
 p[4]=(uint8_t)a.probe_attempts;p[5]=(uint8_t)(a.probe_attempts>>8);
 p[6]=(uint8_t)a.catalogue_attempts;p[7]=(uint8_t)(a.catalogue_attempts>>8);
 p[8]=(uint8_t)a.gate_count;p[9]=(uint8_t)(a.gate_count>>8);
 for(i=0;i<4u;i++){p[10u+i]=(uint8_t)(a.reference_crc>>(8u*i));p[14u+i]=(uint8_t)(a.observed_crc>>(8u*i));}
 p[0]=0x21;
}
static void selector(void){
 stage=0;result=R17_NOT_READY;depth=page=sel=detail=0;memset(&current,0,sizeof(current));
 memset(path,0,sizeof(path));r21_set_mode(case_index);
 frame_map();row(1,"PIXSEL OS   R21",1,0);row(2,"LIVE SD UNPROVEN",1,0);
 row(4,"READ ONLY GATE",0,0);row(6,cases_text[case_index],1,0);
 row(9,"NO HARDWARE ACCESS",0,0);row(11,"LEFT RIGHT CASE",0,0);
 row(13,"A RUN SELECTED",1,0);row(16,"NO WRITES",1,0);
 publish();observer();
}
static void failure_screen(void){
 R21Receipt stats;r21_receipt(&stats);
 frame_map();row(1,"PIXSEL OS   R21",1,0);
 row(2,case_index?"FIXTURE DATA ONLY":"LIVE SD BLOCKED",1,0);
 row(4,status_text[stats.status],1,0);row(7,"NO FILES SHOWN",0,0);
 row(9,"NO HARDWARE ACCESS",0,0);row(13,"START RETRY",1,0);
 row(15,"SELECT CASE MENU",1,0);row(16,"NO WRITES",1,0);
 publish();observer();
}
void main(void){
 uint8_t prev=0,now,k;
 DISPLAY_OFF;BGP_REG=0xe4;SCX_REG=SCY_REG=0;
 set_bkg_data(0,NATIVE_TILE_COUNT,native_tiles);SHOW_BKG;
 selector();
 for(;;){
   poll_vblank();now=joypad();k=now&~prev;prev=now;if(!k)continue;
   if(k&J_SELECT){selector();continue;}
   if(!stage){
      if(k&J_LEFT){case_index=case_index?case_index-1u:R21_MODES-1u;selector();}
      else if(k&J_RIGHT){case_index++;if(case_index==R21_MODES)case_index=0;selector();}
      else if(k&J_A){
        stage=1;r21_set_mode(case_index);reset_root();
        if(current.valid)paint();else failure_screen();
      }
   }else{
       action(k);
       if(!current.valid && (k&(J_START|J_B)))failure_screen();
   }
   observer();
 }
}
