/* CHR-R19 interactive native GB catalogue. R17 page API + exact R15 art.
 * No ROM launch, saves, serial or hardware mapper commands. Never GBOS.GB. */
#include <gb/gb.h>
#include <stdint.h>
#include <string.h>
#include "r17_catalogue.h"
#include "native_assets.h"
static R17Page current;
static char path[R17_PATH_MAX+1u];
static uint8_t parent_sel[R17_MAX_DEPTH], parent_page[R17_MAX_DEPTH], parent_len[R17_MAX_DEPTH];
static uint8_t depth,page,sel,result,detail,seq;
static uint8_t screen[20u*18u];
static char tmp[19];
static uint8_t glyph(char c,uint8_t inverse){
    uint8_t n=(uint8_t)c;
    uint8_t g=glyph_lut[n<128u?n:63u];
    if(g>=192u)return g+inverse;
    return g+96u*inverse;
}
static void row(uint8_t y,const char *s,uint8_t inverse,uint8_t selected){
    uint8_t x=1;uint16_t p=(uint16_t)y*20u;
    screen[p]=0x54;screen[p+19u]=0x55;
    if(selected)screen[p+x++]=0x50u+96u*inverse;
    while(x<19u && *s)screen[p+x++]=glyph(*s++,inverse);
    while(x<19u)screen[p+x++]=glyph(' ',inverse);
}
static void number(char *p,uint32_t n){
    char rev[10];uint8_t i=0;
    do {rev[i++]=(char)('0'+(n%10u));n/=10u;}while(n);
    while(i)*p++=rev[--i];
    *p=0;
}
static const char *backend(void){
#ifdef R19_FIXTURE
    return "SAMPLE CATALOGUE";
#else
    return "LIVE SD BLOCKED";
#endif
}
static void frame_map(void){
    uint8_t i;
    screen[0]=0x51;screen[19]=0x53;
    screen[340]=0x56;screen[359]=0x58;
    for(i=1;i<19;i++){screen[i]=0x52;screen[340u+i]=0x57;}
    for(i=1;i<17u;i++)row(i,"",0,0);
    row(1,"PIXSEL OS   R31",1,0);
    row(2,backend(),1,0);
}
static void publish(void){
    /* GBDK LCD off waits for safe line; complete map only once per interaction. */
    DISPLAY_OFF;
    set_bkg_tiles(0,0,20,18,screen);
    DISPLAY_ON;
    /* Stable internal-WRAM-only observer block for emulator tests; commit marker last. */
    {volatile uint8_t *r=(volatile uint8_t *)0xD000u;uint8_t i;
        r[0]=0;
        r[1]=depth;r[2]=page;r[3]=sel;r[4]=result;r[5]=detail;r[6]=current.valid;r[7]=current.count;
        r[8]=(uint8_t)current.total;r[9]=(uint8_t)(current.total>>8);r[10]=current.more;
        r[11]=++seq;
        for(i=0;i<64u;i++)r[12u+i]=(uint8_t)path[i];
        r[0]=0x19;
    }
}
static void paint(void){
    uint8_t i,n;const R17Entry *e;
    frame_map();
    if(result!=R17_OK || !current.valid){
        row(4,"SD NOT AVAILABLE",1,0);
        row(6,result==R17_NOT_READY?"DRIVER NOT READY":"READ FAILED",0,0);
        row(8,"NO FILES SHOWN",0,0);
        row(12,"NO WRITE COMMANDS",0,0);
        row(15,"START RETRY",1,0);
        row(16,"POWER OFF EXIT",0,0);
        publish();return;
    }
    n=(uint8_t)strlen(path);
    if(!n)row(3,"/ ROOT",0,0);
    else if(n<=18u)row(3,path,0,0);
    else{tmp[0]='>';memcpy(tmp+1,path+n-17u,17u);tmp[18]=0;row(3,tmp,0,0);}
    if(detail){
        e=current.entries+sel;
        row(5,e->name,1,0);
        tmp[0]=0;number(tmp,e->bytes);
        strcat(tmp," BYTES");row(7,tmp,0,0);
        row(9,"SAMPLE METADATA",0,0);
        row(11,"LAUNCH DISABLED",1,0);
        row(15,"B BACK",1,0);
        publish();return;
    }
    strcpy(tmp,"PAGE ");number(tmp+5,(uint32_t)page+1u);strcat(tmp," / ");n=(uint8_t)strlen(tmp);
    number(tmp+n,(current.total+5u)/6u? (current.total+5u)/6u:1u);
    row(4,tmp,0,0);
    for(i=0;i<current.count;i++){
        e=current.entries+i;
        if(e->kind==R17_DIR){tmp[0]='/';strcpy(tmp+1,e->name);}
        else strcpy(tmp,e->name);
        row(5u+i,tmp,i==sel,i==sel);
    }
    if(!current.count)row(6,"NO GB/GBC FILES",0,0);
    row(12,"UP DOWN SELECT",0,0);
    row(13,"LEFT RIGHT PAGE",0,0);
    row(14,"A OPEN OR INFO",0,0);
    row(15,"B PARENT / BACK",1,0);
    row(16,"NO LIVE SD",1,0);
    publish();
}
static void load_page(void){
    result=r17_catalogue_page(path,page,&current);
    if(result!=R17_OK || !current.valid){sel=0;detail=0;return;}
    if(sel>=current.count)sel=0;
}
static void reset_root(void){
    depth=page=sel=detail=0;memset(path,0,sizeof(path));load_page();
}
static void action(uint8_t k){
    uint8_t n,m;const R17Entry *e;
    if(k&J_START){reset_root();paint();return;}
    if(result!=R17_OK||!current.valid){if(k&J_B){reset_root();paint();}return;}
    if(detail){if(k&J_B){detail=0;paint();}return;}
    if(k&J_B){
        if(depth){
            depth--;memset(path+parent_len[depth],0,sizeof(path)-parent_len[depth]);
            page=parent_page[depth];sel=parent_sel[depth];load_page();paint();
        }return;
    }
    if(k&J_A){
        if(!current.count)return;
        e=current.entries+sel;
        if(e->kind==R17_ROM){detail=1;paint();return;}
        if(e->kind!=R17_DIR || depth>=R17_MAX_DEPTH)return;
        n=(uint8_t)strlen(path);m=(uint8_t)strlen(e->name);
        if((uint16_t)n+(n?1u:0u)+m>R17_PATH_MAX)return;
        parent_len[depth]=n;parent_sel[depth]=sel;parent_page[depth]=page;depth++;
        if(n)path[n++]='/';
        strcpy(path+n,e->name);
        page=sel=0;load_page();paint();return;
    }
    if((k&(J_LEFT|J_RIGHT))==J_LEFT&&page){page--;sel=0;load_page();paint();return;}
    if((k&(J_LEFT|J_RIGHT))==J_RIGHT&&current.more){page++;sel=0;load_page();paint();return;}
    if(!current.count)return;
    if((k&(J_UP|J_DOWN))==J_UP){sel=sel?sel-1u:current.count-1u;paint();}
    else if((k&(J_UP|J_DOWN))==J_DOWN){sel++;if(sel>=current.count)sel=0;paint();}
}
void main(void){
    uint8_t prev=0,now;
    DISPLAY_OFF;
    BGP_REG=0xE4;SCX_REG=SCY_REG=0;
    set_bkg_data(0,NATIVE_TILE_COUNT,native_tiles);SHOW_BKG;
    reset_root();paint();
    for(;;){wait_vbl_done();now=joypad();action(now&~prev);prev=now;}
}
