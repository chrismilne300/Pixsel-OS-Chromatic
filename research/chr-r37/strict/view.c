#include <stdint.h>
#define M(a) (*(volatile uint8_t*)(a))
#define NAME(j) ((char *)(0xc200+(uint16_t)(j)*32))
#define S ((volatile struct state*)0xc400)
struct state { uint16_t count; uint32_t tag; uint8_t valid,n,lfn,page,info,prev; uint16_t hits,mask; uint8_t unmatched; };
extern const uint8_t font[2048];
static uint32_t le32(uint16_t a) {uint32_t v=0; uint8_t i; for(i=4;i;i--) v=(v<<8)|M(a+i-1); return v;}
static uint8_t sum(uint16_t a){uint8_t s=0,i;for(i=0;i<11;i++)s=(s>>1)|(s<<7),s+=M(a+i);return s;}
static uint8_t printable(uint8_t c){return c>=32 && c<127;}
static uint8_t rom(uint16_t a){return M(a+8)=='G'&&M(a+9)=='B'&&(M(a+10)==' '||M(a+10)=='C');}
static void alias(uint16_t a,char *p){uint8_t i,j=0;for(i=0;i<8&&M(a+i)!=' ';i++)p[j++]=M(a+i);p[j++]='.';p[j++]='G';p[j++]='B';if(M(a+10)=='C')p[j++]='C';p[j]=0;}
static const uint8_t offs[13]={1,3,5,7,9,14,16,18,20,22,24,28,30};
static uint8_t longname(uint8_t slot,uint16_t a,char *p){
 uint8_t n=0,i,k,b,done=0,last=0,tail[4],len=0,c,seq;uint16_t q;
 if(!slot)return 0;
 for(k=1;k<=slot;k++){
 q=a-(uint16_t)k*32;seq=M(q);
 if(M(q+11)!=15||M(q+12)!=0||M(q+13)!=sum(a)||M(q+26)||M(q+27)|| (seq&0xBF)!=k)return 0;
 for(i=0;i<13;i++){
 c=M(q+offs[i]);b=M(q+offs[i]+1);
 if(done){if(c!=255||b!=255)return 0;continue;}
 if(c==0&&b==0){done=1;continue;}
 if(b||!printable(c)||c=='/'||c==92)return 0;
 tail[len&3]=c;len++;
 if(n<31)p[n++]=c;
 }
 if(seq&0x40){last=1;break;}
 }
 if(!last||len<4)return 0;
 #define U(x) ((x)>='a'&&(x)<='z'?(x)-32:(x))
 if(!((tail[(len-3)&3]=='.'&&U(tail[(len-2)&3])=='G'&&U(tail[(len-1)&3])=='B')||(tail[(len-4)&3]=='.'&&U(tail[(len-3)&3])=='G'&&U(tail[(len-2)&3])=='B'&&U(tail[(len-1)&3])=='C'))) return 0;
 if(len>31)p[30]='~';p[n]=0;return k;
}
static void parse(void){
 uint8_t i,j,lf,slot;uint16_t a,k,bit;uint32_t x;
 S->valid=S->n=S->lfn=S->page=S->info=S->prev=0;S->hits=S->mask=S->unmatched=0;S->count=0;S->tag=0;
 if(M(0xc15a)!=0xa2||M(0xc15b)!=0xd6||M(0xc15c)!=0xa2||M(0xc15d)!=0xd4||M(0xc15e)!=0xa2||M(0xc15f)!=0xc4)return;
 S->count=M(0xc157)|(uint16_t)M(0xc158)<<8;S->tag=le32(0xc136);
 if(!S->count||S->count>1024||S->tag==0xffffffffUL||S->tag>0x0fffffffUL)return;
 S->valid=1;
 for(k=0;k<S->count;k++){x=le32(0xc4a2+k*4);if((x>>4)==S->tag){bit=(uint16_t)1<<(x&15);if(S->mask&bit){S->valid=0;return;}S->mask|=bit;S->hits++;}}
 for(i=0;i<16;i++){
 a=0xd6a2+i*32;if(!M(a))break;
 if(M(a)==0xe5||M(a)==' '||(M(a+11)&0xde)||!rom(a))continue;
 for(j=0;j<8;j++)if(!printable(M(a+j)))break;
 if(j!=8)continue;
 lf=longname(i,a,NAME(S->n));slot=i-lf;
 if(!(S->mask&((uint16_t)1<<slot))){S->unmatched++;continue;}
 if(lf)S->lfn++;else alias(a,NAME(S->n)); S->n++;
 }
}
static void lcd_off(void){if(M(0xff40)&128){while(M(0xff44)<144){}}M(0xff40)=0;}
static void at(uint8_t x,uint8_t y,const char *p){uint16_t a=0x9800+(uint16_t)y*32+x;while(*p&&x<20){M(a++)=*p++;x++;}}
static void hex(uint8_t x,uint8_t y,uint32_t v,uint8_t n){uint8_t i,d;char p[9];for(i=n;i;i--){d=v&15;p[i-1]=d<10?'0'+d:'A'+d-10;v>>=4;}p[n]=0;at(x,y,p);}
static void draw(void){
 uint16_t i;uint8_t row,k,j;char p[21];
 lcd_off();M(0xff4f)=0;
 for(i=0;i<1024;i++)M(0x9800+i)=32;
 at(0,0,"PIXSEL R37C CACHE");at(0,1,"NO LIVE SD ACCESS");
 if(!S->valid){at(0,4,"NO STOCK CACHE");}
 else if(S->info){
 at(0,3,"STOCK CACHE INFO");at(0,5,"SCAN COUNT (HEX)");hex(0,6,S->count,4);
 at(0,8,"CACHE LBA (HEX)");hex(0,9,S->tag,8);
 at(0,11,"LOCATORS HERE (HEX)");hex(0,12,S->hits,4);
 at(0,14,"ROMS/LFN/UNMATCHED");hex(0,15,S->n,2);hex(5,15,S->lfn,2);hex(10,15,S->unmatched,2);
 }else{
 if(!S->n)at(0,4,S->unmatched?"CACHE NOT MATCHED":"NO GB/GBC ALIASES");
 for(k=0;k<6;k++){j=S->page*6+k;if(j>=S->n)break;row=3+k*2;at(0,row,NAME(j));for(i=0;i<20&&NAME(j)[i];i++);if(i==20&&NAME(j)[20]){for(i=20;i<31&&NAME(j)[i];i++)p[i-20]=NAME(j)[i];p[i-20]=0;at(0,row+1,p);}}
 at(0,15,"PAGE");hex(5,15,S->page+1,1);at(7,15,"OF");hex(10,15,(S->n+5)/6,1);
 }
 at(0,17,S->info?"B LIST  A INFO":"LEFT/RIGHT  A INFO");
 M(0xff40)=0x91;
}
static uint8_t keys(void){uint8_t a,b;M(0xff00)=0x20;a=M(0xff00);a=M(0xff00);a=~M(0xff00)&15;M(0xff00)=0x10;b=M(0xff00);b=M(0xff00);b=~M(0xff00)&15;M(0xff00)=0x30;return a|(b<<4);}
void main(void){
 uint16_t i;uint8_t k,e;
 parse();lcd_off();M(0xff42)=M(0xff43)=0;M(0xff47)=0xe4;M(0xff4f)=1;
 for(i=0;i<1024;i++)M(0x9800+i)=0;
 M(0xff4f)=0;M(0xff68)=0x80;for(i=0;i<6;i++)M(0xff69)=255;M(0xff69)=0;M(0xff69)=0;
 for(i=0;i<2048;i++)M(0x8000+i)=font[i];draw();
 while(1){while(M(0xff44)>=144){}while(M(0xff44)<144){}k=keys();e=k&~S->prev;S->prev=k;
 if(e&0x10){S->info=!S->info;draw();}else if((e&0x20)&&S->info){S->info=0;draw();}
 else if(!S->info&&S->valid){if((e&1)&&(S->page+1)*6<S->n){S->page++;draw();}else if((e&2)&&S->page){S->page--;draw();}}}
}
