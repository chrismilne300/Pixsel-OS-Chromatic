/* Independent SameBoy native display regression. No hardware/ROM export. */
#include "gb.h"
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include <stdint.h>
#include <string.h>
static uint32_t pixels[160*144];
static uint32_t rgb(GB_gameboy_t *gb, uint8_t r, uint8_t g,uint8_t b){(void)gb;return ((uint32_t)r<<16)|((uint32_t)g<<8)|b;}
static unsigned dma[256],cart,serial;
static bool wr(GB_gameboy_t *gb,uint16_t a,uint8_t v){
 (void)gb;
 if(a==0xff46)dma[v]++;
 if(a<0x8000||(a>=0xa000&&a<0xc000)){cart++;return false;}
 if(a==0xff01||a==0xff02){serial++;return false;}
 return true;
}
static uint8_t pattern(unsigned i){return (uint8_t)(i*37u+0x5bu);}
int main(int argc,char **argv){
 assert(argc==4);unsigned data=strtol(argv[2],0,16);const int expected=0xc8;assert(data==0xc100||data==0xc200);char *dest=argv[3];
 GB_gameboy_t *gb=GB_init(GB_alloc(),GB_MODEL_CGB_E);
 assert(!GB_load_rom(gb,argv[1]));
 GB_set_pixels_output(gb,pixels);GB_set_rgb_encode_callback(gb,rgb);GB_set_turbo_mode(gb,true,true);
 unsigned char bootrom[0x900]={0};bootrom[0xfc]=0x3e;bootrom[0xfd]=0x11;bootrom[0xfe]=0xe0;bootrom[0xff]=0x50;
 GB_load_boot_rom_from_buffer(gb,bootrom,sizeof bootrom);
 GB_set_write_memory_callback(gb,wr);
 size_t ramsz,oamsz;uint16_t bank;
 uint8_t *ram=GB_get_direct_access(gb,GB_DIRECT_ACCESS_RAM,&ramsz,&bank);
 uint8_t *oam=GB_get_direct_access(gb,GB_DIRECT_ACCESS_OAM,&oamsz,&bank);
 assert(ramsz>=8192&&oamsz>=160);
 // Prevent an uninitialized marker from accidentally passing before native startup.
 ram[0x900]=0xcc;
 uint16_t minsp=0xffff;unsigned long steps;
 for(steps=0;steps<50000000;steps++){
  GB_run(gb);
  uint16_t sp=GB_get_registers(gb)->sp;
  if(sp>=0xc000&&sp<minsp)minsp=sp;
  if(ram[0x900]==0x30)break;
 }
 assert(steps<50000000);
 for(unsigned i=0;i<4;i++)GB_run_frame(gb);
 assert(GB_is_cgb_in_cgb_mode(gb));
 unsigned mismatches=0,driver=0,selectors=0,oammismatch=0,receiptbad=0,pressurebad=0;
 for(unsigned i=0;i<512;i++){
  if(data==0xc100&&i>=0x100&&i<0x120)continue;
  if(ram[i]!=pattern(i)){mismatches++;if(i>=0x125&&i<=0x129)driver++;if(i>=0x1f0&&i<=0x1f2)selectors++;}
 }
 for(unsigned i=0;i<2976;i++)if(ram[0x1000+i]!=pattern(i+67u))receiptbad++;
 for(unsigned i=0;i<1168;i++)if(ram[data-0xc000+0x11+i]!=pattern(i+31u))pressurebad++;
 for(unsigned i=0;i<160;i++)if(oam[i]!=ram[(expected<<8)-0xc000+i])oammismatch++;
 assert(ram[0x901]==64 && ram[0x903]==expected && dma[expected]>=64);
 assert(cart==0&&serial==0&&receiptbad==0&&pressurebad==0&&oammismatch==0);
 assert(minsp>=0xdba0&&ram[0x7ff]==0xa7&&ram[0x8a0]==0x7a);
 if(data==0xc200){assert(!mismatches&&!driver&&!selectors&&!ram[0x902]&&!dma[0xc0]);}
 else {assert(mismatches&&driver==5&&selectors==3&&ram[0x902]==1&&!dma[0xc0]);}
 FILE *fp=fopen(dest,"wb");assert(fp);fprintf(fp,"P6\n160 144\n255\n");
 for(unsigned i=0;i<160*144;i++){fputc((pixels[i]>>16)&255,fp);fputc((pixels[i]>>8)&255,fp);fputc(pixels[i]&255,fp);}fclose(fp);
 printf("{\"native_model\":517,\"data_base\":\"%04x\",\"shadow_base\":\"%02x00\",\"frames\":%u,\"cpu_steps\":%lu,\"dma_count\":%u,\"dma_c0\":%u,\"dma_c8\":%u,\"driver_workspace_mismatches\":%u,\"cursor_mismatches\":%u,\"selector_mismatches\":%u,\"hardware_oam_mismatch\":%u,\"receipt_mismatches\":%u,\"static_mismatches\":%u,\"native_fault\":%u,\"minimum_sp\":\"%04x\",\"cart_writes\":%u,\"serial_writes\":%u,\"physical_access\":false}\n",data,expected,ram[0x901],steps,dma[expected],dma[0xc0],dma[0xc8],mismatches,driver,selectors,oammismatch,receiptbad,pressurebad,ram[0x902],minsp,cart,serial);
 GB_dealloc(gb);return 0;
}
