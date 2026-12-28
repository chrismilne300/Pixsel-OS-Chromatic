#ifndef R28_CHAIN_GUARD_H
#define R28_CHAIN_GUARD_H
#include "geometry.h"
/* R06 next_cluster semantics + R20 16-cluster bound, fixture-known starts.
 * Return codes 1 accepted, 3 pair/mirror rejection, 4 cycle/shared/budget,
 * 5 bad/free/reserved or out-of-volume chain. This is NOT general discovery. */
uint8_t r28_chain_guard(const R27Geometry *g,const uint32_t *roots,
                        R27VerifiedRead verified_read,uint8_t *scratch,uint8_t *mirror);
#endif
