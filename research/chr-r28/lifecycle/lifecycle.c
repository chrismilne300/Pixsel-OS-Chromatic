/* Internal fixture-only test program, no device initialization or firmware export. */
#include <stdint.h>
#include <string.h>
#include <gb/gb.h>
volatile uint8_t __at(0xd000) receipt[16];
static uint8_t block[512], terminal, calls;
uint8_t raw_read(uint32_t lba,uint8_t *dest) __sdcccall(0) __naked {
 (void)lba;(void)dest;
 __asm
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
  call #0x0e5f
  add sp,#8
  ret
 __endasm;
}
uint8_t raw_close(void) __sdcccall(0) __naked {
 __asm
  call #0x0a24
  ret
 __endasm;
}
static uint8_t read_one(uint32_t lba) {
 uint8_t e;
 if(terminal)return 0xe1;
 /* Driver uses FFFFFFFF as inactive cursor. Reject requests that would
  * advance into that sentinel (or use it) before calling raw assembly. */
 if(lba>=0xfffffffeUL){memset(block,0,sizeof(block));terminal=1;return 0xe2;}
 calls++;
 memset(block,0xa5,sizeof(block));
 e=raw_read(lba,block);
 if(e){memset(block,0,sizeof(block));terminal=1;}
 return e;
}
static uint8_t close_stream(void) {
 uint8_t e;
 if(terminal)return 0xe1;
 calls++;
 e=raw_close();terminal=1;
 return e;
}
static uint8_t all(uint8_t value) {
 uint16_t i;
 for(i=0;i<512;i++)if(block[i]!=value)return 0;
 return 1;
}
static uint8_t match(uint32_t lba) {
 uint16_t i;
 for(i=0;i<512;i++)if(block[i]!=(uint8_t)(i*3u+(uint8_t)lba)) return 0;
 return 1;
}
static void record(uint8_t index,uint8_t e) {receipt[index]=e;}
void main(void) {
 uint8_t mode,e,count;
 disable_interrupts();
 /* Only this initial fixture setup writes the cursor: no reset per read. */
 *(volatile uint8_t*)0xc001=255;*(volatile uint8_t*)0xc002=255;
 *(volatile uint8_t*)0xc003=255;*(volatile uint8_t*)0xc004=255;
 *(volatile uint8_t*)0xc005=0;
 mode=*(volatile const uint8_t*)0x7f00;
 memset((void*)receipt,0xff,sizeof(receipt));
 receipt[4]=mode;count=0;
 if(mode==9){e=close_stream();record(5+count++,e);}
 else if(mode==10){e=read_one(0xfffffffeUL);record(5+count++,e);receipt[11]=all(0);}
 else if(mode==11){e=read_one(0xfffffffdUL);record(5+count++,e);receipt[11]=e?all(0):match(0xfffffffdUL);e=close_stream();record(5+count++,e);}
 else{
  e=read_one(42);record(5+count++,e);receipt[11]=e?all(0):match(42);
  if(mode==0){
   e=read_one(43);record(5+count++,e);receipt[11]&=e?all(0):match(43);
   e=read_one(43);record(5+count++,e);receipt[11]&=e?all(0):match(43);
   e=read_one(99);record(5+count++,e);receipt[11]&=e?all(0):match(99);
   e=close_stream();record(5+count++,e);
  }else if(mode==8){e=close_stream();record(5+count++,e);}
  else if(mode!=5){
   e=read_one(mode==7?43:42);record(5+count++,e);receipt[11]&=e?all(0):match(mode==7?43:42);
  }
 }
 e=read_one(123);record(5+count++,e);receipt[12]=calls;receipt[13]=count;
 receipt[14]=terminal;receipt[15]=mode;
 receipt[0]='R';receipt[1]='2';receipt[2]='8';receipt[3]='L';
 for(;;){}
}
