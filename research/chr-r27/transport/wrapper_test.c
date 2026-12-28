#include <gb/gb.h>
#include <stdint.h>
extern uint8_t r27_fetch(uint32_t lba,uint8_t *dest) __sdcccall(0);
volatile uint8_t __at(0xc020) r27_case;
volatile uint8_t __at(0xc021) r27_mode;
volatile uint8_t __at(0xd000) receipt[16];
static uint8_t sector[512];
void main(void){
 uint16_t i;
 disable_interrupts();
 for(i=0;i<16;i++)receipt[i]=0;
 r27_case=0;
 r27_mode=0;
 receipt[4]=r27_fetch(0x12ffffff,sector);
 for(i=0;i<512;i++){ if(sector[i]!=(uint8_t)i){receipt[5]=1;break;} }
 r27_mode=1;receipt[6]=r27_fetch(0x12ffffff,sector);
 r27_mode=2;receipt[7]=r27_fetch(0x12ffffff,sector);
 r27_mode=3;receipt[8]=r27_fetch(0x12ffffff,sector);
 r27_mode=4;receipt[9]=r27_fetch(0x12ffffff,sector);receipt[10]=sector[0];
 receipt[3]='N';receipt[2]='7';receipt[1]='2';receipt[0]='R';
 while(1){}
}
