#ifndef R17_CATALOGUE_H
#define R17_CATALOGUE_H
#include <stdint.h>
#define R17_PAGE 6u
#define R17_MAX_RETURNED 256u
#define R17_PATH_MAX 63u
#define R17_MAX_DEPTH 4u
#define R17_DIR 1u
#define R17_ROM 2u
typedef struct {char name[13]; uint8_t kind; uint32_t bytes;} R17Entry;
typedef struct {
    R17Entry entries[R17_PAGE]; /* staging visible only when valid == 1 */
    uint32_t fingerprint;       /* diagnostic only, not cryptographic identity */
    uint16_t total, epoch;
    uint8_t count, valid, more;
} R17Page;
enum {R17_OK=0,R17_NOT_READY,R17_PATH,R17_IO,R17_LIMIT,R17_PAGE_RANGE};
/* NO hardware provider shipped. Independently qualify any future provider:
 * begin succeeds only for validated read-only FAT32 geometry, chain bounds,
 * authenticated session, deadlines and CRC/pair checks; clean is sticky error,
 * epoch changes at any loss of identity. Fixture provider is internal only. */
uint8_t r17_provider_begin(void);
uint8_t r17_provider_clean(void);
uint16_t r17_provider_epoch(void);
/* Empty or <=4 SFN components. Nonrecursive. Only consume if OK and valid. */
uint8_t r17_catalogue_page(const char *path,uint8_t page,R17Page *out);
#endif
