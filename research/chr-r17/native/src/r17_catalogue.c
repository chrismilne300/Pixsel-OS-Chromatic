/* CHR-R17 one-directory bounded page catalogue.
 * Exact recovered Petit FatFs logic, original wrapper. No hardware IO. */
#include <stdint.h>
#include <string.h>
#include "pff.h"
#include "r17_catalogue.h"
static FATFS fs;
static uint8_t upper(uint8_t c){return c>='a'&&c<='z'?c-32u:c;}
static uint8_t alias_char(uint8_t c){
    c=upper(c);
    if((c>='A'&&c<='Z')||(c>='0'&&c<='9'))return 1;
    /* safe subset of portable SFN aliases */
    return c=='_'||c=='-'||c=='~'||c=='$'||c=='!'||c=='#'||c=='%'||
           c=='&'||c==39||c=='('||c==')'||c=='@'||c=='^'||c==96||c=='{'||c=='}';
}
static uint8_t component(const char *s,uint8_t n){
    uint8_t b=0,e=0,d=0,i,c;
    if(!n||n>12u)return 0;
    for(i=0;i<n;i++){
        c=(uint8_t)s[i];
        if(c=='.'){if(!b||d)return 0;d=1;continue;}
        if(!alias_char(c))return 0;
        if(d)e++;else b++;
    }
    return b>0u&&b<=8u&&e<=3u&&(!d||e);
}
static uint8_t path_ok(const char *path){
    uint8_t i=0,start=0,depth=0,c;
    if(!path)return 0;
    if(!path[0])return 1;
    for(i=0;i<=R17_PATH_MAX;i++){
        c=(uint8_t)path[i];
        if(c=='/'||c==0){
            if(!component(path+start,i-start)||++depth>R17_MAX_DEPTH)return 0;
            if(c==0)return 1;
            start=i+1u;
        }
    }
    return 0;
}
static uint8_t name_len(const char s[13]){
    uint8_t i;for(i=0;i<13u;i++)if(!s[i])return i;return 0;
}
static uint8_t rom_name(const char *s,uint8_t n){
    if(n>=3u&&s[n-3u]=='.'&&upper(s[n-2u])=='G'&&upper(s[n-1u])=='B')return 1;
    if(n>=4u&&s[n-4u]=='.'&&upper(s[n-3u])=='G'&&upper(s[n-2u])=='B'&&upper(s[n-1u])=='C')return 1;
    return 0;
}
static uint32_t fold(uint32_t h,uint8_t b){return ((h<<5)|(h>>27))^b;}
static uint8_t fail(R17Page *out,uint8_t why){memset(out,0,sizeof(*out));return why;}
uint8_t r17_catalogue_page(const char *path,uint8_t page,R17Page *out){
    DIR d;FILINFO f;R17Entry *r;
    uint16_t start=(uint16_t)page*R17_PAGE,seen,total=0,epoch;
    uint8_t n,kind,i,ended=0;
    uint32_t h=0x52313721UL,v;
    if(!out)return R17_PATH;
    memset(out,0,sizeof(*out));
    if(!path_ok(path))return R17_PATH;
    if(start>=R17_MAX_RETURNED)return R17_PAGE_RANGE;
    if(!r17_provider_begin())return R17_NOT_READY;
    epoch=r17_provider_epoch();
    if(pf_mount(&fs)!=FR_OK||fs.fs_type!=FS_FAT32||
       !r17_provider_clean()||epoch!=r17_provider_epoch())return R17_IO;
    if(pf_opendir(&d,path)!=FR_OK||!r17_provider_clean()||
       d.clust<2u||d.clust>=fs.n_fatent)return R17_IO;
    /* Scan to EOF before exposing even an early page; no partial results. */
    for(seen=0;seen<=R17_MAX_RETURNED;seen++){
        memset(&f,0,sizeof(f));
        if(pf_readdir(&d,&f)!=FR_OK||!r17_provider_clean()||
           epoch!=r17_provider_epoch())return fail(out,R17_IO);
        if(!f.fname[0]){ended=1;break;}
        if(seen==R17_MAX_RETURNED)return fail(out,R17_LIMIT);
        n=name_len(f.fname);
        if(!component(f.fname,n))return fail(out,R17_IO);
        if(f.fattrib&(AM_HID|AM_SYS|AM_VOL))continue;
        if(f.fattrib&AM_DIR){if(f.fsize)return fail(out,R17_IO);kind=R17_DIR;}
        else if(f.fsize&&rom_name(f.fname,n))kind=R17_ROM;
        else continue;
        for(i=0;i<n;i++)h=fold(h,(uint8_t)f.fname[i]);
        h=fold(h,kind);v=f.fsize;
        for(i=0;i<4u;i++){h=fold(h,(uint8_t)v);v>>=8;}
        if(total>=start&&out->count<R17_PAGE){
            r=&out->entries[out->count++];memcpy(r->name,f.fname,n+1u);
            r->kind=kind;r->bytes=f.fsize;
        }
        total++;
    }
    if(!ended||!r17_provider_clean()||epoch!=r17_provider_epoch())return fail(out,R17_IO);
    if(start>=total&&page!=0u)return fail(out,R17_PAGE_RANGE);
    out->epoch=epoch;out->total=total;out->fingerprint=h;
    out->more=(uint16_t)(start+out->count)<total;
    out->valid=1;
    return R17_OK;
}
