#ifndef CHR_R08_MEMORY_GATE_H
#define CHR_R08_MEMORY_GATE_H
#include <stdbool.h>
#include <stdint.h>

enum chr_r08_phase {
    CHR_BOOT, CHR_MENU_STRESS, CHR_GAMEPLAY_UVC, CHR_PRE_BLE,
    CHR_POST_BLE, CHR_CONNECTED_STRESS, CHR_TEARDOWN, CHR_PHASES
};
enum { CHR_TASKS=4 }; /* FPGA TX, FPGA RX, LVGL, power manager */
typedef struct {
    uint32_t free_bytes, largest, minimum;
} chr_r08_heap;
typedef struct {
    enum chr_r08_phase phase;
    chr_r08_heap internal, dma;
    uint32_t lv_total, lv_free, lv_largest, lv_peak_used;
    uint32_t stack_free[CHR_TASKS]; /* stack high-water bytes, lifetime */
} chr_r08_sample;
/* Engineering floors must come from approved, measured workload requirements.
   Synthetic floors are ONLY for host test; no physical thresholds chosen. */
typedef struct {
    bool approved;
    chr_r08_heap internal, dma;
    uint32_t lv_free, lv_largest, stack_free[CHR_TASKS];
} chr_r08_floors;
enum chr_r08_result { CHR_GATE_OK, CHR_GATE_UNQUALIFIED,
    CHR_GATE_SEQUENCE, CHR_GATE_INVALID, CHR_GATE_BELOW_FLOOR };
enum chr_r08_result chr_r08_mem_gate(const chr_r08_sample *samples,
    unsigned count, const chr_r08_floors *floors);
#endif
