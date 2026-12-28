#ifndef R24_TITLES_H
#define R24_TITLES_H
#include <stdint.h>
#include "r17_catalogue.h"
#define R24_TITLE_MAX 32u
#define R24_HEADER 16u
#define R24_REC 48u
#define R24_MAX_RECORDS 256u
#define R24_MANIFEST "PXTITLES.PXM"
enum {R24_TITLE_OK=0,R24_TITLE_ABSENT,R24_TITLE_INVALID,R24_TITLE_SCOPE,R24_TITLE_IO};
typedef uint8_t (*R24Read)(void *ctx,uint32_t off,uint8_t *dst,uint8_t n);
typedef uint8_t (*R24Clean)(void *ctx);
typedef uint16_t (*R24Epoch)(void *ctx);
/* Parent paths are caller's trusted actual SFN paths (NOT metadata input).
 * The reader must already be scoped to the reserved local manifest in that
 * actual directory, started after verification of file identity/length.
 * On TITLE_IO/SCOPE discard the catalogue as well; on INVALID fall back to SFN
 * only when transport remains clean. Never use a title to navigate or launch.
 * unique_key_verified means exact selected SFN occurs once in complete parent
 * directory under same epoch; this is a separate qualification gate.
 * Size/alias scope is presentation-only, not content authentication.
 */
uint8_t r24_title_lookup(const R17Page *page,uint8_t selected,
 const char *page_parent,const char *manifest_parent,uint8_t unique_key_verified,uint32_t manifest_len,
 R24Read read,R24Clean clean,R24Epoch epoch,void *ctx,
 char title[R24_TITLE_MAX+1u]);
#endif
