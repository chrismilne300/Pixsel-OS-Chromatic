#pragma once
#include <stdint.h>
void CS_HIGH(void);
void CS_LOW(void);
uint8_t rcv_spi(void);
void xmit_spi(uint8_t x);
void disk_access_start(void);
void disk_access_finish(void);
void init_spi(void);
void on_disk_init(void);
void dly_100us(void);
