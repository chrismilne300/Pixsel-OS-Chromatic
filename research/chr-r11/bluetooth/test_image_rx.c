#include "chr_r11_image_rx.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static const uint8_t expected[] = {
  0x21,0x49,0x10,0x04,0x00,0x04,0x00,
  0x00,0xf8,0xe0,0x07,0x1f,0x00,0xff,0xff,
  0x00,0x00,0xe0,0xff,0xff,0x07,0x00,0xfc,
  0x00,0x82,0x10,0x84,0x10,0x02,0xf0,0x87,
  0x04,0x21,0x08,0x42,0x1f,0x84,0x14,0xff,0xdc
};
static void check_zero(const chr_r11_image_rx_t *rx)
{
    assert(!rx->owner && !rx->used && !rx->ready && !rx->fault);
    for (size_t i=0;i<sizeof(rx->frame);i++) assert(!rx->frame[i]);
}
static void check_unchanged(const uint8_t *out)
{
    for (size_t i=0;i<CHR_R11_IMAGE_PIXELS_BYTES;i++) assert(out[i]==0x5a);
}

int main(int argc,char **argv)
{
    uint8_t packet[CHR_R11_IMAGE_FRAME_BYTES];
    assert(sizeof(expected)==sizeof(packet));
    if (argc==2) {
        FILE *f=fopen(argv[1],"rb");
        assert(f && fread(packet,1,sizeof(packet),f)==sizeof(packet));
        assert(fgetc(f)==EOF && fclose(f)==0);
        assert(!memcmp(packet,expected,sizeof(packet)));
        printf("ACTUAL_JAVA_FRAME verified exact expected bytes\n");
    } else {
        assert(argc==1);
        memcpy(packet,expected,sizeof(packet));
        printf("SOURCE_DERIVED_C_FIXTURE (NOT actual Java execution)\n");
    }

    chr_r11_image_rx_t rx={0};
    uint8_t out[CHR_R11_IMAGE_PIXELS_BYTES];
    memset(out,0x5a,sizeof(out));
    assert(!chr_r11_image_begin(&rx,0));
    assert(!chr_r11_image_take(&rx,1,out));
    assert(chr_r11_image_feed(&rx,1,packet,1)==CHR_R11_IMAGE_REJECTED);
    check_unchanged(out);
    assert(chr_r11_image_begin(&rx,1));
    assert(!chr_r11_image_begin(&rx,2));
    assert(chr_r11_image_feed(&rx,2,packet,sizeof(packet))==CHR_R11_IMAGE_REJECTED);
    assert(!chr_r11_image_abort(&rx,2));
    assert(chr_r11_image_feed(&rx,1,packet,sizeof(packet))==CHR_R11_IMAGE_READY);
    assert(!chr_r11_image_take(&rx,2,out));
    check_unchanged(out);
    assert(chr_r11_image_take(&rx,1,out));
    assert(!memcmp(out,packet+7,sizeof(out)));
    check_zero(&rx);
    assert(!chr_r11_image_take(&rx,1,out));

    /* All two-fragment boundaries, including header and final checksum split. */
    for (size_t split=1;split<sizeof(packet);split++) {
        memset(out,0x5a,sizeof(out));
        assert(chr_r11_image_begin(&rx,3));
        assert(chr_r11_image_feed(&rx,3,packet,split)==CHR_R11_IMAGE_MORE);
        assert(!chr_r11_image_take(&rx,3,out));
        check_unchanged(out);
        assert(chr_r11_image_feed(&rx,3,packet+split,sizeof(packet)-split)==CHR_R11_IMAGE_READY);
        assert(chr_r11_image_take(&rx,3,out));
        assert(!memcmp(out,packet+7,sizeof(out)));
        check_zero(&rx);
    }
    assert(chr_r11_image_begin(&rx,4));
    for (size_t i=0;i<sizeof(packet);i++)
        assert(chr_r11_image_feed(&rx,4,packet+i,1)==
              (i==sizeof(packet)-1 ? CHR_R11_IMAGE_READY : CHR_R11_IMAGE_MORE));
    assert(chr_r11_image_take(&rx,4,out));
    assert(!memcmp(out,packet+7,sizeof(out)));
    check_zero(&rx);

    /* Each single-bit corruption is rejected, including all header bytes. */
    unsigned corrupt=0;
    for (size_t i=0;i<sizeof(packet);i++) for(unsigned bit=0;bit<8;bit++) {
        uint8_t bad[sizeof(packet)]; memcpy(bad,packet,sizeof(bad));
        bad[i]^=(uint8_t)(1u<<bit);
        memset(out,0x5a,sizeof(out));
        assert(chr_r11_image_begin(&rx,5));
        assert(chr_r11_image_feed(&rx,5,bad,sizeof(bad))==CHR_R11_IMAGE_REJECTED);
        assert(!chr_r11_image_take(&rx,5,out));
        check_unchanged(out);
        assert(!chr_r11_image_begin(&rx,6));
        assert(chr_r11_image_feed(&rx,5,packet,sizeof(packet))==CHR_R11_IMAGE_REJECTED);
        assert(chr_r11_image_abort(&rx,5)); check_zero(&rx); corrupt++;
    }

    /* Timeout/cancel/disconnect simulations at every incomplete prefix. */
    for (size_t i=1;i<sizeof(packet);i++) {
        assert(chr_r11_image_begin(&rx,6));
        assert(chr_r11_image_feed(&rx,6,packet,i)==CHR_R11_IMAGE_MORE);
        assert(chr_r11_image_abort(&rx,6)); check_zero(&rx);
        assert(chr_r11_image_feed(&rx,6,packet+i,sizeof(packet)-i)==CHR_R11_IMAGE_REJECTED);
    }
    assert(chr_r11_image_begin(&rx,7));
    assert(chr_r11_image_feed(&rx,7,packet,sizeof(packet))==CHR_R11_IMAGE_READY);
    assert(chr_r11_image_abort(&rx,7)); check_zero(&rx);
    memset(out,0x5a,sizeof(out));
    assert(!chr_r11_image_take(&rx,7,out)); check_unchanged(out);
    uint8_t extra[sizeof(packet)+1]; memcpy(extra,packet,sizeof(packet)); extra[sizeof(packet)]=0;
    assert(chr_r11_image_begin(&rx,8));
    assert(chr_r11_image_feed(&rx,8,extra,sizeof(extra))==CHR_R11_IMAGE_REJECTED);
    assert(chr_r11_image_abort(&rx,8)); check_zero(&rx);
    assert(chr_r11_image_begin(&rx,9));
    assert(chr_r11_image_feed(&rx,9,packet,sizeof(packet))==CHR_R11_IMAGE_READY);
    assert(chr_r11_image_feed(&rx,9,extra,1)==CHR_R11_IMAGE_REJECTED);
    assert(!chr_r11_image_take(&rx,9,out)); check_unchanged(out);
    assert(chr_r11_image_abort(&rx,9)); check_zero(&rx);
    assert(chr_r11_image_begin(&rx,10));
    assert(chr_r11_image_feed(&rx,10,NULL,1)==CHR_R11_IMAGE_REJECTED);
    assert(chr_r11_image_abort(&rx,10)); check_zero(&rx);
    assert(chr_r11_image_begin(&rx,11));
    assert(chr_r11_image_feed(&rx,11,packet,0)==CHR_R11_IMAGE_REJECTED);
    assert(chr_r11_image_abort(&rx,11)); check_zero(&rx);
    printf("PASS 39 split points, byte-by-byte, %u single-bit corruptions, 39 prefix aborts, owner isolation, overrun/extra/empty/null rejection, no early output, atomic take+clear\n",corrupt);
    printf("RX_CONTEXT_BYTES %zu (host ABI only)\n",sizeof(rx));
    return 0;
}
