#include "discover.h"
#include <string.h>
#ifdef __SDCC
#include <gb/gb.h>
volatile uint8_t __at(0xd000) receipt[48];
#else
#include <stdio.h>
static uint8_t receipt[48];
#endif
static uint8_t scratch[512],mirror[512],test_mode,seen_data,invalid_fetch;
static uint16_t calls;
static void put32(uint8_t *p,uint32_t v){p[0]=v;p[1]=v>>8;p[2]=v>>16;p[3]=v>>24;}
static void entry(uint8_t *p,uint8_t first,uint8_t attr,uint32_t cluster){
 memset(p,' ',11);p[0]=first;p[11]=attr;p[20]=cluster>>16;p[21]=cluster>>24;p[26]=cluster;p[27]=cluster>>8;
}
static uint8_t media(uint32_t lba,uint8_t *out){
 uint8_t i;calls++; memset(out,0,512);
 if(lba==32||lba==544){
  for(i=2;i<30;i++)put32(out+4u*i,0x0fffffffUL);
  if(test_mode==1)put32(out+4u*3,3);
  if(test_mode==2&&lba==544)put32(out+4u*3,4);
  if(test_mode==3)put32(out+4u*4,0);
  if(test_mode==4)put32(out+4u*3,4);
  if(test_mode==6)put32(out+4u*2,5);
  return 1;
 }
 if(lba==1056){
  entry(out,'A',0x10,3);
  if(test_mode==5)entry(out+32,'B',0x10,3);
  else if(test_mode==7)entry(out+32,'B',0x10,0);
  else if(test_mode==8){for(i=1;i<16;i++)entry(out+32u*i,'B',0x10,i+4u);}
  else entry(out+32,'B',0x10,4);
  if(test_mode==6){for(i=2;i<16;i++)entry(out+32u*i,'F',0x20,25);}
  return 1;
 }
 if(lba==1057){entry(out,'.',0x10,3);entry(out+32,'N',0x10,8);return 1;}
 if(lba==1058)return 1;
 if(lba==1059&&test_mode==6){entry(out,'X',0x10,9);return 1;}
 if(lba==1062){seen_data|=1;return 1;}
 if(lba==1063&&test_mode==6){seen_data|=2;return 1;}
 invalid_fetch=1;return 0;
}
static void test(void){
 R27Geometry g={0,66581UL,32,512,1,2,65525UL,1056};
 uint8_t result,i;
 const uint8_t expected[]={1,4,3,5,4,4,1,5,4};
 for(i=0;i<sizeof(expected);i++){
  test_mode=i;calls=0;seen_data=0;invalid_fetch=0;
  result=r30_discover(&g,media,scratch,mirror);
  receipt[4+4u*i]=result;receipt[5+4u*i]=calls;receipt[6+4u*i]=seen_data;receipt[7+4u*i]=invalid_fetch;
  if(result!=expected[i]||invalid_fetch||(i==0&&seen_data!=1)||(i==6&&seen_data!=3)) {receipt[1]=i+1;return;}
 }
 receipt[1]=0;receipt[2]=sizeof(expected);receipt[0]=0xa9;
}
#ifdef __SDCC
void main(void){__asm di __endasm;test();for(;;){}}
#else
int main(void){uint8_t i;test();for(i=0;i<9u;i++)printf("case %u result %u calls %u visits %u invalid %u\n",i,receipt[4+4u*i],receipt[5+4u*i],receipt[6+4u*i],receipt[7+4u*i]);return receipt[1]!=0;}
#endif
