/* Host-only fixture for exact pinned Magic Trick beta.38 source functions.
 * No real device API is defined. Any operation except fake Ping/Enter/Exit
 * and fixed-block read fails the test. The generated include is not vendored. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef int esp_err_t;
enum {ESP_OK, ESP_ERR_NO_MEM, ESP_ERR_INVALID_RESPONSE, ESP_ERR_TIMEOUT, ESP_ERR_INVALID_STATE};
enum { kCartLinkOp_Ping=0, kCartLinkOp_Enter=1, kCartLinkOp_Exit=4, kCartBulkBlockSize=1024 };
typedef struct { int Operation; uint8_t Tag,Status,Count,Data[4]; } CartLinkResponse_t;
static bool bulk, entered, HeldForIntro, read_fail, exit_fail, enter_fail;
static unsigned enters, exits, reads, pings, timeout_pings, ping_state, checks;
static uint8_t block[2][1024];
static const char* esp_err_to_name(int x) {return x==0 ? "ok" : "fixture_error";}
#define pdMS_TO_TICKS(x) (x)
static void vTaskDelay(unsigned ticks) {(void)ticks;}
static int CartBulk_Begin(void) {assert(!bulk); bulk=true; return ESP_OK;}
static void CartBulk_End(void) {assert(bulk); bulk=false;}
static int CartLink_TransactionOnce(int op, uint16_t addr, uint8_t val, CartLinkResponse_t *r) {
    assert(op==kCartLinkOp_Ping && !addr && !val);
    if (++pings<=timeout_pings) return ESP_ERR_TIMEOUT;
    *r=(CartLinkResponse_t){.Count=4,.Data={0,ping_state,3,10}};
    return ESP_OK;
}
static int CartLink_Transaction(int op, uint16_t addr, uint8_t val, CartLinkResponse_t *r) {
    assert(bulk && !addr && !val);
    *r=(CartLinkResponse_t){0};
    if(op==kCartLinkOp_Enter) { ++enters; entered=true; return enter_fail ? ESP_ERR_TIMEOUT : ESP_OK; }
    assert(op==kCartLinkOp_Exit); ++exits; entered=false; return exit_fail ? ESP_ERR_TIMEOUT : ESP_OK;
}
static int CartBulk_ReadBlock(uint16_t addr,uint8_t *b) {
    assert(entered && bulk && !addr && reads<2);
    memcpy(b,block[reads++],1024); return read_fail ? ESP_ERR_TIMEOUT : ESP_OK;
}
#include "pinned_boot_functions.inc"
static void reset(unsigned a,unsigned b) {
    enters=exits=reads=pings=timeout_pings=0; ping_state=2;
    bulk=entered=HeldForIntro=read_fail=exit_fail=enter_fail=false;
    memset(block[0],a,1024); memset(block[1],b,1024);
}
static void check(int expected,bool present,bool dedicated,unsigned e,unsigned x,unsigned r,unsigned p) {
    bool found=true,magic=false;
    assert(CartridgePresent(&found,&magic,false)==expected);
    assert(found==present && magic==dedicated && enters==e && exits==x && reads==r && pings==p);
    assert(!bulk && !entered && !HeldForIntro);
    ++checks;
}
int main(void) {
    reset(0xf0,0xf0); check(ESP_OK,false,false,1,1,2,1);
    reset(0x00,0x00); check(ESP_OK,false,false,1,1,2,1);
    reset(0xff,0xff); check(ESP_OK,false,false,1,1,2,1);
    reset(0x00,0xff); check(ESP_ERR_INVALID_RESPONSE,true,false,1,1,2,1);
    reset(0xf0,0xf0); block[1][0x120]=42; check(ESP_OK,true,false,1,1,2,1);
    reset(0xaa,0xaa); check(ESP_OK,true,false,1,1,1,1);
    reset(0xff,0xff); block[0][0x130]=0x42; check(ESP_OK,true,false,1,1,1,1);
    reset(0xaa,0xaa); memcpy(block[0]+0x134,"MAGIC TRICK",12); check(ESP_OK,true,true,1,1,1,1);
    /* Title spoof produces the same label: explicitly proves the upstream
     * title-only shortcut is insufficient to prove any hardware identity. */
    reset(0x55,0xff); memcpy(block[0]+0x134,"MAGIC TRICK",12); check(ESP_OK,true,true,1,1,1,1);
    reset(0xaa,0xaa); read_fail=true; check(ESP_ERR_TIMEOUT,true,false,1,1,1,1);
    reset(0xaa,0xaa); exit_fail=true; check(ESP_ERR_TIMEOUT,true,false,1,1,1,1);
    reset(0xaa,0xaa); enter_fail=true; check(ESP_ERR_TIMEOUT,true,false,1,1,0,1);
    reset(0xaa,0xaa); timeout_pings=5; check(ESP_ERR_TIMEOUT,true,false,0,0,0,5);
    reset(0xaa,0xaa); timeout_pings=3; check(ESP_OK,true,false,1,1,1,4);
    reset(0xaa,0xaa); ping_state=3; check(ESP_ERR_INVALID_STATE,true,false,0,0,0,1);
    reset(0xaa,0xaa); ping_state=0; check(ESP_OK,false,false,0,0,0,1);
    printf("PASS %u fixture scenarios: open bus, unknown, title spoof, cleanup, bounded retries\n",checks);
}
