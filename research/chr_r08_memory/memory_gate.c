#include "memory_gate.h"
static bool heap_valid(chr_r08_heap h) {
    return h.largest<=h.free_bytes && h.minimum<=h.free_bytes;
}
static bool heap_floor(chr_r08_heap h, chr_r08_heap f) {
    return h.free_bytes>=f.free_bytes && h.largest>=f.largest && h.minimum>=f.minimum;
}
enum chr_r08_result chr_r08_mem_gate(const chr_r08_sample *s,
        unsigned count, const chr_r08_floors *f) {
    if (!f || !f->approved || !heap_valid(f->internal) || !heap_valid(f->dma) ||
        !f->internal.minimum || !f->internal.largest || !f->dma.minimum ||
        !f->dma.largest || !f->lv_free || !f->lv_largest || f->lv_largest>f->lv_free)
        return CHR_GATE_UNQUALIFIED;
    for (unsigned t=0;t<CHR_TASKS;t++) if (!f->stack_free[t]) return CHR_GATE_UNQUALIFIED;
    if (!s || count!=CHR_PHASES) return CHR_GATE_SEQUENCE;
    for (unsigned i=0;i<count;i++) {
        const chr_r08_sample *p=&s[i];
        if (p->phase!=(enum chr_r08_phase)i) return CHR_GATE_SEQUENCE;
        if (!heap_valid(p->internal) || !heap_valid(p->dma) ||
            !p->lv_total || p->lv_free>p->lv_total || p->lv_largest>p->lv_free ||
            p->lv_peak_used>p->lv_total ||
            (i && p->lv_total!=s[0].lv_total))
            return CHR_GATE_INVALID;
        if (!heap_floor(p->internal,f->internal) || !heap_floor(p->dma,f->dma) ||
            p->lv_free<f->lv_free || p->lv_largest<f->lv_largest)
            return CHR_GATE_BELOW_FLOOR;
        for (unsigned t=0;t<CHR_TASKS;t++)
            if (p->stack_free[t]<f->stack_free[t]) return CHR_GATE_BELOW_FLOOR;
    }
    return CHR_GATE_OK;
}
