#!/usr/bin/env python3
"""Compile ModRetro's exact button.c against deterministic host stubs.
No connection to serial, HID, radio, FPGA or any hardware. The event-bit
consumer is a bounded model of fpga_tx.c:146-151 and :235-237, not FreeRTOS.
"""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

PINS = {
    "components/button/button.c": "fa636adce43a72fe84603a44dc4e6b1d801043ca3faf7ecd05ea9c790829155a",
    "components/button/button.h": "4507c7dd3dbaf4af8768773d7a38727c11e2f5825fbcdeb3888f5ce10fd6058f",
    "main/fpga_tx.c": "56825e2d8fedd885dc6be80f5f43c8df2b26f51d0b8780a7c86c7a03224389e1",
    "esp32t/src/rtl/BSP/system_monitor.sv": "e4f15ef12ce06470db93516d2b0fa6986f7d305d6cd0ca86813225ced822c43e",
}
STUBS = {
"mutex.h": """#pragma once
enum { kMutexKey_Buttons, kMutexResult_Ok };
static int Mutex_Take(int key){(void)key; return kMutexResult_Ok;}
static int Mutex_Give(int key){(void)key; return kMutexResult_Ok;}
""",
"esp_log.h": """#pragma once
#define ESP_LOGE(...) ((void)0)
""",
"osd.h": """#pragma once
#include <stdbool.h>
static bool visible;
static bool OSD_IsVisible(void){return visible;}
""",
"esp_console.h": """#pragma once
#include <stdlib.h>
#include <string.h>
typedef int esp_err_t;
#define ESP_OK 0
#define ESP_ERR_INVALID_ARG 0x102
typedef struct {const char *command,*help; int (*func)(int,char**); void *argtable;} esp_console_cmd_t;
static int esp_console_cmd_register(const esp_console_cmd_t *c){(void)c;return 0;}
""",
"freertos/queue.h": """#pragma once
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
typedef struct {size_t cap,item,n,r,w;uint8_t *buf;} StaticQueue_t;
typedef StaticQueue_t *QueueHandle_t;
#define configASSERT(x) assert(x)
#define pdMS_TO_TICKS(x) (x)
#define pdPASS 1
static QueueHandle_t xQueueCreateStatic(size_t cap,size_t item,uint8_t *buf,StaticQueue_t *q){
 *q=(StaticQueue_t){cap,item,0,0,0,buf};return q;
}
static int xQueueSend(QueueHandle_t q,const void *p,int ticks){
 (void)ticks;if(q->n==q->cap)return 0;
 memcpy(q->buf+q->w*q->item,p,q->item);q->w=(q->w+1)%q->cap;q->n++;return 1;
}
static int xQueueReceive(QueueHandle_t q,void *p,int ticks){
 (void)ticks;if(!q->n)return 0;
 memcpy(p,q->buf+q->r*q->item,q->item);q->r=(q->r+1)%q->cap;q->n--;return 1;
}
""",
}
HARNESS = r"""
#include <assert.h>
#include <stdio.h>
#include "button.c"
static bool event_pending;
static unsigned callback_count;
static uint16_t fpga_latched;
static void notify(void){callback_count++;event_pending=true;}
/* fpga_tx.c: one dequeue for one event-group bit, clear-on-exit.
 * system_monitor.sv: retain MCU_buttons until reset or next command. */
static bool consume(void) {
 if(!event_pending)return false;
 event_pending=false;
 fpga_latched=Button_GetPokedInputs() & 0x1ff;
 return true;
}
static void reset_fixture(void) {
 _PokedInputsHandle=NULL; _PokeHandler=NULL; _PrevButtons=0;
 memset(_Ctx,0,sizeof(_Ctx)); visible=false;
 event_pending=false; callback_count=0; fpga_latched=0;
 Button_RegisterOnButtonPokeCb(notify);
}
int main(void){
 reset_fixture();
 Button_PokeInputs(kButtonBits_A);
 assert(consume() && fpga_latched==kButtonBits_A);
 Button_PokeInputs(kButtonBits_None);
 assert(consume() && fpga_latched==0);
 puts("PASS: paced press/release drains to neutral");

 reset_fixture();
 Button_PokeInputs(kButtonBits_A);
 Button_PokeInputs(kButtonBits_None);
 assert(callback_count==2);
 assert(consume() && fpga_latched==kButtonBits_A);
 assert(_PokedInputsHandle->n==1 && !consume());
 puts("REPRODUCED: coalesced event bit strands queued release; latch retains A");

 reset_fixture();
 for(int i=0;i<10;i++) Button_PokeInputs(kButtonBits_A);
 Button_PokeInputs(kButtonBits_None);
 assert(callback_count==10 && _PokedInputsHandle->n==10);
 assert(consume() && fpga_latched==kButtonBits_A);
 for(int i=0;i<9;i++) assert(Button_GetPokedInputs()==kButtonBits_A);
 assert(_PokedInputsHandle->n==0);
 puts("REPRODUCED: full 10-entry queue drops neutral release");

 reset_fixture();
 Button_PokeInputs(kButtonBits_A);
 assert(consume() && fpga_latched==kButtonBits_A);
 visible=true;
 Button_PokeInputs(kButtonBits_None);
 assert(!event_pending && fpga_latched==kButtonBits_A);
 puts("REPRODUCED: OSD transition routes release locally, not FPGA");

 reset_fixture();
 visible=true;
 Button_PokeInputs(kButtonBits_A);
 assert(!event_pending);
 assert(Button_GetState(kButton_A)==kButtonState_Pressed);
 Button_PokeInputs(kButtonBits_MenuEnAlt);
 assert(consume() && fpga_latched==kButtonBits_MenuEnAlt);
 puts("PASS: OSD local action and alternate menu forwarding as source");
 return 0;
}
"""
def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: chr_r04_input_queue_repro.py /path/to/source-root")
    source=Path(sys.argv[1])
    original={}
    for path, expected in PINS.items():
        data=(source/path).read_bytes()
        assert hashlib.sha256(data).hexdigest()==expected, f"hash mismatch: {path}"
        original[path]=data
    with tempfile.TemporaryDirectory(prefix="chr04queue-") as folder:
        p=Path(folder)
        for name in ("button.c","button.h"):
            (p/name).write_bytes(original["components/button/"+name])
        for name,data in STUBS.items():
            out=p/name
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_text(data)
        (p/"test.c").write_text(HARNESS)
        subprocess.run(["cc","-std=c11","-O0","-fsanitize=undefined","-fno-sanitize-recover=all",
                        "-I",folder,str(p/"test.c"),"-o",str(p/"test")],check=True)
        subprocess.run([str(p/"test")],check=True,timeout=5)
if __name__=="__main__":
    main()
