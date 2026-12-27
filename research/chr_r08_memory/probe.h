#ifndef CHR_R08_PROBE_H
#define CHR_R08_PROBE_H
#include "memory_gate.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
/* Only UI-owner after lv_init, valid stable handles, serialized invocation.
   Caller-owned record, no RF, no writes to peripheral or filesystem.
   This link-only root is intentionally never called by R08. */
bool chr_r08_mem_probe(enum chr_r08_phase phase,
    const TaskHandle_t tasks[CHR_TASKS], chr_r08_sample *out);
#endif
