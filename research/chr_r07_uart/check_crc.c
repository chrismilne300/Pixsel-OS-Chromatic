/* Actual unmodified upstream CRC decoder + synthetic frame check. */
#include "crc8_sae_j1850.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void){
  char line[256];unsigned id,v[6],seen=0;
  while(fgets(line,sizeof(line),stdin)){
    if(sscanf(line,"FRAME %u %x %x %x %x %x %x",&id,&v[0],&v[1],&v[2],&v[3],&v[4],&v[5])!=7)continue;
    assert(id<3 && !(seen&(1u<<id)));seen|=1u<<id;
    uint8_t b[6];for(unsigned i=0;i<6;i++){assert(v[i]<256);b[i]=(uint8_t)v[i];}
    assert(crc8_sae_j1850_decode(b,sizeof(b)));assert(b[0]==0x8f&&b[1]==2&&b[2]==2);
    unsigned word=(b[3]<<8)|b[4];
    assert(word==(id==1?0x0208:0x0200));
    printf("R07_STOCK_CRC_ACCEPT case=%u raw=%04x gameplay_gate=%u\n",id,word,(word&0x300)==0x200);
  }
  assert(seen==7);puts("R07_UART_ATOMICITY_WITNESS_PASS not_full_FPGA");
}
