#ifndef R21_GATE_H
#define R21_GATE_H
#include <stdint.h>
#include "r17_catalogue.h"
/* All modes below are synthetic test cases. No production or cartridge backend. */
enum R21Mode {R21_UNBOUND=0,R21_GOOD,R21_DRIFT,R21_WRONG_REF,R21_REJECT,R21_ID_CHANGE,R21_LATE_READ,R21_MODES};
enum R21Status {R21_IDLE=0,R21_BLOCKED,R21_PAIR_FAIL,R21_REF_FAIL,R21_CATALOGUE_FAIL,R21_PASS};
typedef struct {
 uint8_t mode,status;
 uint16_t probe_attempts,catalogue_attempts,gate_count;
 uint32_t reference_crc,observed_crc;
} R21Receipt;
void r21_set_mode(uint8_t);
uint8_t r21_gate_page(const char *,uint8_t,R17Page *);
void r21_receipt(R21Receipt *);
#endif
