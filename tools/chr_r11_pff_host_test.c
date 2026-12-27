/* CHR-R11 synthetic-memory-only test for existing Petit FatFs R0.03a.
 * No media handles, no cartridge code, no disk_writep implementation.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "pff.h"
#include "diskio.h"
#include "chr_r11_fixture.h"

#if !PF_USE_READ || !PF_USE_DIR || !PF_USE_LSEEK || PF_USE_WRITE || !PF_FS_FAT32 || PF_FS_FAT12 || PF_FS_FAT16
#error Expected read-only FAT32 configuration
#endif

#define CHECK(test) do { if (!(test)) { fprintf(stderr, "FAIL %d: %s\n", __LINE__, #test); return 1; } } while (0)

static const struct fixture_sector *sectors;
static unsigned n_sectors, calls, injected;
static uint32_t capacity, fault_lba;

DSTATUS disk_initialize(void) { return 0; }
DRESULT disk_readp(uint8_t *buff, uint32_t lba, uint16_t offset, uint16_t count) {
    if (++calls > 512 || !buff || lba >= capacity || offset > 512u || count > 512u - offset) return RES_PARERR;
    if (lba == fault_lba) { injected++; return RES_ERROR; }
    for (unsigned i=0; i<n_sectors; i++) {
        if (sectors[i].lba == lba) {
            memcpy(buff, sectors[i].bytes + offset, count);
            return RES_OK;
        }
    }
    return RES_ERROR; /* no access beyond explicitly embedded fixture sectors */
}

static int exercise(const char *name, const struct fixture_sector *media, unsigned n,
                    uint32_t cap, uint32_t fail_sector, const char *alias, const uint8_t *expected,
                    unsigned size) {
    sectors=media; n_sectors=n; capacity=cap; fault_lba=UINT32_MAX; calls=0; injected=0;
    FATFS fs;
    DIR dir;
    FILINFO info;
    uint8_t buf[64], actual[1103];
    unsigned found=0, count=0, cursor=0;
    uint16_t br=0;
    CHECK(size==sizeof actual);
    CHECK(pf_mount(&fs)==FR_OK);
    CHECK(pf_opendir(&dir, "")==FR_OK);
    for (unsigned i=0; i<8; i++) {
        CHECK(pf_readdir(&dir, &info)==FR_OK);
        if (!info.fname[0]) break;
        count++;
        if (!strcmp(info.fname,alias)) {
            CHECK(info.fsize==size && !(info.fattrib&0x10));
            found++;
        }
    }
    CHECK(found==1 && count==2);
    CHECK(pf_open("MISSING.BIN")==FR_NO_FILE);
    CHECK(pf_open(alias)==FR_OK);
    while(cursor<size) {
        CHECK(pf_read(buf, sizeof buf, &br)==FR_OK);
        unsigned want=size-cursor;
        if (want>sizeof buf) want=sizeof buf;
        CHECK(br==want);
        memcpy(actual+cursor,buf,br);
        cursor+=br;
    }
    CHECK(!memcmp(expected,actual,size));
    CHECK(pf_read(buf,sizeof buf,&br)==FR_OK && br==0);
    CHECK(pf_lseek(510)==FR_OK);
    CHECK(pf_read(buf,10,&br)==FR_OK && br==10 && !memcmp(buf,expected+510,10));
    CHECK(pf_lseek(size+5)==FR_OK); /* source clips higher offsets, adapter must reject them */
    CHECK(pf_read(buf,1,&br)==FR_OK && br==0);
    unsigned normal_calls=calls;

    /* A read crossing discontiguous clusters returns partial bytes with an error.
     * Adapter must discard all partial output, even if br is nonzero. */
    CHECK(pf_open(alias)==FR_OK && pf_lseek(510)==FR_OK);
    fault_lba=fail_sector;
    FRESULT r=pf_read(buf,10,&br);
    CHECK(r==FR_DISK_ERR && injected==1 && br==2);
    CHECK(pf_read(buf,1,&br)==FR_NOT_OPENED && br==0);
    printf("PFF_FIXTURE_PASS %s bytes=%u entries=%u reads=%u fault_partial=%u failed_calls=%u\n",
           name,size,count,normal_calls,2u,injected);
    return 0;
}

int main(void) {
    int failed = 0;
    failed |= exercise("MBR_TEXT", mbr_text, sizeof mbr_text/sizeof mbr_text[0],
                       MBR_CAPACITY, MBR_FAILURE_LBA, "PIXSEL.TXT", original, sizeof original);
    failed |= exercise("SFD_BINARY", sfd_binary, sizeof sfd_binary/sizeof sfd_binary[0],
                       SFD_CAPACITY, SFD_FAILURE_LBA, "PIXSEL.BIN", binary, sizeof binary);
    return failed;
}
