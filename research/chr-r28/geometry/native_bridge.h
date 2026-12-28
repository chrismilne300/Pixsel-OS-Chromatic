#ifndef R27_BRIDGE_H
#define R27_BRIDGE_H
#include <stdint.h>
extern volatile uint8_t __at(0xc020) r27_case;
extern volatile uint8_t __at(0xc021) r27_mode;
extern uint16_t r27_raw;
extern uint16_t r27_pairs;
extern uint16_t r27_max_raw;
extern uint16_t r27_max_pairs;
extern uint8_t r27_sticky;
extern uint8_t r28_gate;
void r27_session(uint8_t fixture_case,uint16_t epoch);
#ifdef R27_DIRECT_FIXTURE
uint8_t r27_fixture_fetch(uint32_t lba,uint8_t *destination);
#endif
#endif
