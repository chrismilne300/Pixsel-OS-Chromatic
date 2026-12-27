/* CHR-R11 HOST ONLY: use actual LVGL 8.4 RAM image descriptor and existing
 * renderer. No transport or hardware attachment, target hooks or storage. */
#include "lvgl.h"
#include "chr_r11_image_rx.h"
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#if LV_COLOR_DEPTH != 16 || LV_COLOR_16_SWAP != 0
#error "Requires R07 pinned 16-bit unswapped LVGL configuration"
#endif
#define W 160
#define H 144
#define IW 4
#define IH 4
#define BG 0x4208u
/* Host capture copies only. No second full-screen target allocation. */
static lv_color_t drawbuf[W*H], captured[W*H];
static unsigned flush_count;
static void flush(lv_disp_drv_t *drv,const lv_area_t *a,lv_color_t *p) {
    assert(a->x1>=0 && a->y1>=0 && a->x2<W && a->y2<H);
    for(int y=a->y1;y<=a->y2;++y)for(int x=a->x1;x<=a->x2;++x)
        captured[y*W+x]=*p++;
    ++flush_count; lv_disp_flush_ready(drv);
}
static void refresh(lv_disp_t *d,lv_obj_t *s) {
    unsigned n=flush_count;
    lv_obj_invalidate(s); lv_refr_now(d);
    assert(flush_count>n);
}
/* The FPGA reserves exactly F81F and extracts green bits [10:6].  Setting
 * bit 5 avoids the key while preserving the panel's effective RGB666. */
static uint16_t opaque_pixel(uint16_t p) { return p==0xf81f ? 0xf83f : p; }
static uint32_t panel_rgb666(uint16_t p) {
    uint32_t r=(p>>11)&31,g=(p>>6)&31,b=p&31;
    return (((b<<1)|(b&1))<<12)|(((g<<1)|(g&1))<<6)|((r<<1)|(r&1));
}
static uint16_t expected[16] = {
    0xf800,0x07e0,0x001f,0xffff, 0,0xffe0,0x07ff,0xfc00,
    0x8200,0x8410,0x0210,0x87f0, 0x2104,0x4208,0x841f,0xff14
};
static void render(const uint8_t *payload,bool log_crop) {
    assert(sizeof(lv_color_t)==2);
    assert(panel_rgb666(0xf81f)==panel_rgb666(0xf83f));
    assert(opaque_pixel(0xf81f)!=0xf81f);
    /* This static descriptor and buffer are stable until the widget is
     * deleted; a future target owner must be the LVGL task, not BLE callback. */
    static lv_color_t pixels[IW*IH];
    static lv_img_dsc_t image;
    for(unsigned i=0;i<IW*IH;++i) {
        uint16_t v=(uint16_t)(payload[i*2]|((uint16_t)payload[i*2+1]<<8));
        assert(v==expected[i]);
        pixels[i].full=opaque_pixel(v);
    }
    memset(&image,0,sizeof(image));
    image.header.cf=LV_IMG_CF_TRUE_COLOR; image.header.w=IW; image.header.h=IH;
    image.data_size=sizeof(pixels); image.data=(const uint8_t *)pixels;
    lv_init();
    lv_img_decoder_dsc_t opened;
    assert(lv_img_decoder_open(&opened,&image,lv_color_black(),0)==LV_RES_OK);
    assert(opened.img_data==image.data); /* built-in RAM descriptor path */
    lv_img_decoder_close(&opened);
    static lv_disp_draw_buf_t db;
    lv_disp_draw_buf_init(&db,drawbuf,NULL,W*H);
    static lv_disp_drv_t drv; lv_disp_drv_init(&drv);
    drv.hor_res=W;drv.ver_res=H;drv.draw_buf=&db;drv.full_refresh=1;drv.flush_cb=flush;
    lv_disp_t *d=lv_disp_drv_register(&drv); assert(d);
    lv_obj_t *s=lv_disp_get_scr_act(d); lv_obj_remove_style_all(s);
    lv_color_t bg; bg.full=BG;
    lv_obj_set_style_bg_color(s,bg,0); lv_obj_set_style_bg_opa(s,LV_OPA_COVER,0);
    lv_obj_t *img=lv_img_create(s); lv_obj_remove_style_all(img);
    lv_img_set_src(img,&image); lv_img_set_antialias(img,false);
    lv_img_set_pivot(img,0,0); lv_obj_set_pos(img,40,40);
    refresh(d,s);
    unsigned checks=0;
    for(int y=0;y<H;++y)for(int x=0;x<W;++x) {
        uint16_t c=BG;
        if(x>=40 && x<44 && y>=40 && y<44)c=opaque_pixel(expected[(y-40)*IW+x-40]);
        assert(captured[y*W+x].full==c); ++checks;
    }
    printf("CHR_R11_NATIVE_RGB565_RASTER_PASS pixels=%u\n",checks); fflush(stdout);
    /* Pinned LVGL's software transform adds 0x80 before >>8, rounding
     * to nearest source pixel. Prior +4 samples were half-pixel ties
     * and selected the next pixel. Test all 32x32 output crop pixels
     * against the exact inverse-zoom/rounding relationship instead. */
    lv_img_set_zoom(img,LV_IMG_ZOOM_NONE*8); refresh(d,s);
    unsigned zoom_checks=0;
    for(int y=0;y<32;++y)for(int x=0;x<32;++x) {
        int ix=(x+4)/8,iy=(y+4)/8;
        uint16_t c=(ix<IW && iy<IH)?opaque_pixel(expected[iy*IW+ix]):BG;
        uint16_t got=captured[(40+y)*W+40+x].full;
        if(got!=c)fprintf(stderr,"zoom mismatch x=%d y=%d got=%04x expected=%04x\n",x,y,got,c);
        assert(got==c); ++zoom_checks;
    }
    assert(captured[0].full==BG && captured[W*H-1].full==BG);
    /* Actual 32x32 crop read back from LVGL's capture buffer, as
     * explicit little-endian RGB565 (not re-rendered input). */
    if(log_crop) {
        printf("CHR_R11_LVGL_ZOOM_CROP_RGB565LE_HEX=");
        for(int y=0;y<32;++y)for(int x=0;x<32;++x) {
            uint16_t v=captured[(40+y)*W+40+x].full;
            printf("%02x%02x",(unsigned)(v&255),(unsigned)(v>>8));
        }
        putchar('\n'); fflush(stdout);
    }
    lv_obj_del(img); lv_img_cache_invalidate_src(&image); refresh(d,s);
    for(unsigned i=0;i<W*H;++i){assert(captured[i].full==BG);++checks;}
    memset(pixels,0,sizeof(pixels));
    printf("CHR_R11_LVGL_RAM_IMAGE_PASS dims=4x4 payload_bytes=%zu native_teardown_checks=%u zoom_crop_checks=%u chroma_key_math=PASS host_drawbuf_bytes=%zu\n",
        sizeof(pixels),checks,zoom_checks,sizeof(drawbuf));
}
/* Actual receiver source consumes an exact Java-sender-generated packet;
 * a bad checksum must not produce a displayable payload. */
int main(int argc,char **argv) {
    if(argc!=3){fprintf(stderr,"Usage: %s sender_packet.bin palette|magenta\n",argv[0]);return 2;}
    bool magenta=!strcmp(argv[2],"magenta");
    assert(magenta || !strcmp(argv[2],"palette"));
    if(magenta)expected[0]=0xf81f;
    FILE *fp=fopen(argv[1],"rb"); assert(fp);
    uint8_t packet[40], payload[CHR_R11_IMAGE_PIXELS_BYTES], bad[40];
    assert(fread(packet,1,sizeof(packet),fp)==sizeof(packet)); assert(fgetc(fp)==EOF);
    fclose(fp);
    chr_r11_image_rx_t rx={0};
    assert(chr_r11_image_begin(&rx,1));
    memcpy(bad,packet,sizeof(bad));bad[39]^=1;
    assert(chr_r11_image_feed(&rx,1,bad,sizeof(bad))==CHR_R11_IMAGE_REJECTED);
    assert(!chr_r11_image_take(&rx,1,payload));
    assert(!chr_r11_image_begin(&rx,2));
    assert(chr_r11_image_abort(&rx,1));
    /* Start clean session, chunk boundary splits header and pixel pairs. */
    assert(chr_r11_image_begin(&rx,2));
    assert(chr_r11_image_feed(&rx,2,packet,3)==CHR_R11_IMAGE_MORE);
    assert(!chr_r11_image_take(&rx,2,payload));
    assert(chr_r11_image_feed(&rx,2,packet+3,17)==CHR_R11_IMAGE_MORE);
    assert(chr_r11_image_feed(&rx,2,packet+20,20)==CHR_R11_IMAGE_READY);
    assert(!chr_r11_image_take(&rx,1,payload));
    assert(chr_r11_image_take(&rx,2,payload));
    assert(!chr_r11_image_take(&rx,2,payload));
    render(payload,!magenta);
    memset(payload,0,sizeof(payload));
    return 0;
}
