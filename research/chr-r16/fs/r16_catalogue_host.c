/* Host-only Petit FatFs catalogue; no hardware / paths / device API.
 * Reuse pinned PFF parser. Synthetic immutable metadata sectors only.
 * Never compiled for an actual cart. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include "pff.h"
#include "diskio.h"
#include "r16_fixture.h"

#define MAX_CALLS 512u
#define MAX_ENTRIES 64u
#define MAX_DIRS 16u
#define MAX_DEPTH 4u
#define PATH_CAP 64u
static const struct fixture_case *active;
static unsigned reads, faults, visited_count, initialized;
static uint32_t visited[MAX_DIRS];
static uint32_t fault_lba;
static int inject;

struct rom { char path[PATH_CAP]; uint32_t size; };
struct listing { struct rom rom[MAX_ENTRIES]; unsigned count; };

DSTATUS disk_initialize(void){
    initialized++;
    if (!active || initialized!=1){faults++;return STA_NOINIT;}
    return 0;
}
DRESULT disk_readp(uint8_t* dest,uint32_t sector,uint16_t off,uint16_t count){
    if (faults || !active || !dest || sector>=active->capacity || off>512u ||
        count>512u-off || reads>=MAX_CALLS){
        faults++;
        return RES_PARERR;
    }
    reads++;
    if(inject && sector==fault_lba){faults++;return RES_ERROR;}
    for (unsigned i=0;i<active->count;i++) {
        if (active->sectors[i].lba==sector) {
            memcpy(dest,active->sectors[i].bytes+off,count);
            return RES_OK;
        }
    }
    /* Reject all unmapped LBAs, including file payload references */
    faults++;
    return RES_ERROR;
}
static int alias_ok(const char *name) {
    static const char valid[]="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-$~!#%&'()@^`{}";
    if(!name[0])return 0;
    unsigned base=0,ext=0,dots=0;
    for (unsigned i=0;i<13;i++){
        char c=name[i];
        if(c==0) return base>0 && base<=8 && ext<=3 && (dots==0 || ext>0);
        if(c=='.'){if(dots || base==0)return 0;dots++;continue;}
        if(!strchr(valid,c))return 0;
        if(dots)ext++;else base++;
    }
    return 0;
}
static int eligible(const FILINFO *f){
    const char *ext=strrchr(f->fname,'.');
    return f->fsize>0 && ext &&
        (!strcmp(ext,".GB") || !strcmp(ext,".GBC") ||
         !strcmp(ext,".gb") || !strcmp(ext,".gbc"));
}
static int scan(struct listing *stage,const char *path,unsigned depth,const FATFS *geom){
    DIR dir;
    FILINFO info;
    if(depth>MAX_DEPTH || visited_count>=MAX_DIRS ||
            pf_opendir(&dir,path)!=FR_OK || faults)return 0;
    uint32_t id=dir.clust; /* zero reserved for FAT16 static root */
    if((id && (id<2u || id>=geom->n_fatent)) || (!id && depth))return 0;
    for(unsigned i=0;i<visited_count;i++) if(visited[i]==id)return 0;
    visited[visited_count++]=id;
    for(unsigned total=0;total<MAX_ENTRIES;total++){
        memset(&info,0,sizeof(info));
        if(pf_readdir(&dir,&info)!=FR_OK || faults)return 0;
        if(!info.fname[0]) return 1;
        if(!alias_ok(info.fname))return 0;
        if(info.fattrib&(AM_HID|AM_SYS))continue;
        char child[PATH_CAP];
        int n=snprintf(child,sizeof(child),"%s%s%s",path,path[0]?"/":"",info.fname);
        if(n<0 || (unsigned)n>=sizeof(child))return 0;
        if(info.fattrib&AM_DIR) {
            if(info.fsize!=0 || !scan(stage,child,depth+1u,geom))return 0;
        } else if(eligible(&info)){
            if(stage->count>=MAX_ENTRIES)return 0;
            for(unsigned i=0;i<stage->count;i++)if(!strcmp(stage->rom[i].path,child))return 0;
            strcpy(stage->rom[stage->count].path,child);
            stage->rom[stage->count].size=info.fsize;
            stage->count++;
        }
    }
    return 0;
}
/* Atomic replacement on complete success. No cached results on failure.
 * This host fixture-only contract does not authenticate live media. */
static int catalogue(const struct fixture_case *c,int should_fail,struct listing *out){
    struct listing stage={0};FATFS geom={0};
    memset(out,0,sizeof(*out));
    active=c; reads=faults=initialized=visited_count=0;
    inject=should_fail;fault_lba=c->fault_lba;
    if(pf_mount(&geom)!=FR_OK || faults || geom.fs_type!=(c->type==32?FS_FAT32:FS_FAT16))return 0;
    if(!scan(&stage,"",0,&geom) || faults)return 0;
    *out=stage;
    return 1;
}
static const struct rom expected[]={
    {"PXR15A.GB",32768u},{"OTHER.GBC",65536u},
    {"GB/NESTED/TEST2.GB",32768u},{"GB/DEMO.GB",32768u},
    {"GB/LONGNA~1.GBC",65536u},{"GBC/COLOUR.GBC",32768u}
};
int main(void){
    struct listing out={0};
    for(unsigned i=0;i<sizeof(cases)/sizeof(cases[0]);i++){
        const struct fixture_case *c=&cases[i];
        if(c->cycle){
            assert(!catalogue(c,0,&out));
            assert(out.count==0);
            printf("DIRECTORY_LOOP_REJECT %s reads=%u faults=%u count=%u\n",c->name,reads,faults,out.count);
            continue;
        }
        assert(catalogue(c,0,&out));
        assert(visited_count==4);
        assert(out.count==sizeof(expected)/sizeof(expected[0]));
        printf("LIST_PASS %s FS=FAT%u read_calls=%u dirs=%u ROMs=%u\n",c->name,c->type,reads,visited_count,out.count);
        for(unsigned j=0;j<out.count;j++){
            assert(!strcmp(expected[j].path,out.rom[j].path));
            assert(expected[j].size==out.rom[j].size);
            printf(" CANDIDATE %s %u\n",out.rom[j].path,(unsigned)out.rom[j].size);
        }
        /* failure after earlier candidates staged: never return partial listing */
        assert(!catalogue(c,1,&out)); assert(out.count==0 && faults>0);
        printf("FAULT_ATOMIC_REJECT %s read_calls=%u count=%u\n",c->name,reads,out.count);
    }
    puts("PFF_NESTED_CATALOGUE_ALL_PASS");
}
