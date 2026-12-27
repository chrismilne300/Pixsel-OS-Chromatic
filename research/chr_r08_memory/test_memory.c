#include "memory_gate.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    /* Arbitrary synthetic thresholds, never suggested device floors. */
    chr_r08_floors f={true,{1000,500,500},{800,400,300},500,250,{100,100,100,100}};
    chr_r08_sample base[CHR_PHASES], s[CHR_PHASES];
    for (unsigned i=0;i<CHR_PHASES;i++)
        base[i]=(chr_r08_sample){(enum chr_r08_phase)i,{3000,1000,2000},{2000,900,1500},32768,1000,600,32000,{200,200,200,200}};
    unsigned checks=0;
#define CHECK(expr,expected) do { assert((expr)==(expected)); checks++; } while(0)
    CHECK(chr_r08_mem_gate(base,CHR_PHASES,&f),CHR_GATE_OK);
    CHECK(chr_r08_mem_gate(base,CHR_PHASES-1,&f),CHR_GATE_SEQUENCE);
    CHECK(chr_r08_mem_gate(NULL,CHR_PHASES,&f),CHR_GATE_SEQUENCE);
    CHECK(chr_r08_mem_gate(base,CHR_PHASES,NULL),CHR_GATE_UNQUALIFIED);
    chr_r08_floors no=f; no.approved=false;
    CHECK(chr_r08_mem_gate(base,CHR_PHASES,&no),CHR_GATE_UNQUALIFIED);
    no=f; no.dma.minimum=0;
    CHECK(chr_r08_mem_gate(base,CHR_PHASES,&no),CHR_GATE_UNQUALIFIED);
    for (unsigned p=0;p<CHR_PHASES;p++) {
#define MUTATE(field,val,expected) do { memcpy(s,base,sizeof(s)); s[p].field=(val); CHECK(chr_r08_mem_gate(s,CHR_PHASES,&f),expected); } while(0)
        MUTATE(phase,(enum chr_r08_phase)((p+1)%CHR_PHASES),CHR_GATE_SEQUENCE);
        MUTATE(internal.largest,400,CHR_GATE_BELOW_FLOOR);
        MUTATE(internal.minimum,400,CHR_GATE_BELOW_FLOOR);
        MUTATE(dma.largest,399,CHR_GATE_BELOW_FLOOR);
        MUTATE(dma.minimum,299,CHR_GATE_BELOW_FLOOR);
        MUTATE(dma.minimum,2001,CHR_GATE_INVALID);
        MUTATE(internal.largest,3001,CHR_GATE_INVALID);
        MUTATE(lv_largest,249,CHR_GATE_BELOW_FLOOR);
        MUTATE(lv_largest,1001,CHR_GATE_INVALID);
        MUTATE(lv_free,32769,CHR_GATE_INVALID);
        MUTATE(lv_peak_used,32769,CHR_GATE_INVALID);
        for(unsigned t=0;t<CHR_TASKS;t++) MUTATE(stack_free[t],99,CHR_GATE_BELOW_FLOOR);
    }
    printf("R08_MEMORY_GATE_HOST_PASS checks=%u synthetic_only=1\n",checks);
}
