#include "probe.h"
#include "esp_heap_caps.h"
#include "lvgl.h"
#include <stddef.h>
_Static_assert(sizeof(StackType_t)==1, "ESP32 stack units must be bytes");
static chr_r08_heap cap_info(uint32_t caps) {
    multi_heap_info_t i;
    heap_caps_get_info(&i,caps);
    return (chr_r08_heap){i.total_free_bytes,i.largest_free_block,i.minimum_free_bytes};
}
bool chr_r08_mem_probe(enum chr_r08_phase phase,
        const TaskHandle_t tasks[CHR_TASKS], chr_r08_sample *out) {
    if (!out || !tasks || (unsigned)phase>=CHR_PHASES) return false;
    for (unsigned i=0;i<CHR_TASKS;i++) if (!tasks[i]) return false;
    chr_r08_sample s={0};
    s.phase=phase;
    /* Overlapping capability subsets: never sum these figures. */
    s.internal=cap_info(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);
    s.dma=cap_info(MALLOC_CAP_INTERNAL|MALLOC_CAP_DMA);
    lv_mem_monitor_t m={0};
    lv_mem_monitor(&m);
    s.lv_total=m.total_size;
    s.lv_free=m.free_size;
    s.lv_largest=m.free_biggest_size;
    s.lv_peak_used=m.max_used;
    for (unsigned i=0;i<CHR_TASKS;i++) s.stack_free[i]=uxTaskGetStackHighWaterMark(tasks[i]);
    *out=s;
    return true;
}
