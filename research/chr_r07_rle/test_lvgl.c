/* Genuine LVGL 8.4 software render comparison. No images written to disk. */
#include "lvgl.h"
#include "adapter.h"
#include "rle.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define W 160
#define H 144
static lv_color_t draw[W*H],frame[W*H],ref[W*H];
static unsigned flushed;
static void flush(lv_disp_drv_t *drv,const lv_area_t *a,lv_color_t *data){
    assert(a->x1>=0&&a->y1>=0&&a->x2<W&&a->y2<H);
    for(int y=a->y1;y<=a->y2;y++)for(int x=a->x1;x<=a->x2;x++)
        frame[y*W+x]=*data++;
    flushed++;lv_disp_flush_ready(drv);
}
#define PAIR(n) extern const lv_img_dsc_t n,n##_raw
PAIR(menu_controls);PAIR(menu_display);PAIR(menu_palette);PAIR(menu_palette_gbc);PAIR(menu_status);PAIR(menu_system);
#define ITEM(n) {#n,&n,&n##_raw}
static const struct {const char *name;const lv_img_dsc_t *packed,*raw;} items[]={
 ITEM(menu_controls),ITEM(menu_display),ITEM(menu_palette),ITEM(menu_palette_gbc),ITEM(menu_status),ITEM(menu_system)};
static void refresh(lv_disp_t *d,lv_obj_t *s){unsigned n=flushed;lv_obj_invalidate(s);lv_refr_now(d);assert(flushed>n);}
int main(void){
    lv_init();assert(chr_r07_register_decoder());
    static lv_disp_draw_buf_t db;lv_disp_draw_buf_init(&db,draw,NULL,W*H);
    static lv_disp_drv_t drv;lv_disp_drv_init(&drv);drv.hor_res=W;drv.ver_res=H;drv.flush_cb=flush;drv.draw_buf=&db;drv.full_refresh=1;
    lv_disp_t *d=lv_disp_drv_register(&drv);assert(d);
    lv_obj_t *scr=lv_disp_get_scr_act(d);lv_obj_remove_style_all(scr);
    lv_obj_set_style_bg_color(scr,lv_color_hex(0x31997a),0);lv_obj_set_style_bg_opa(scr,LV_OPA_COVER,0);
    lv_obj_t *img=lv_img_create(scr);lv_obj_remove_style_all(img);
    const int cases[][4]={{5,7,255,0},{-13,-11,255,0},{57,81,255,0},{3,15,127,96}};
    unsigned count=0,lines=0;
    for(unsigned k=0;k<sizeof(items)/sizeof(items[0]);k++){
       const lv_img_dsc_t *c=items[k].packed,*r=items[k].raw;
       lv_img_decoder_dsc_t ds;assert(lv_img_decoder_open(&ds,c,lv_color_black(),0)==LV_RES_OK&&ds.img_data==NULL);
       unsigned p=r->header.cf==LV_IMG_CF_TRUE_COLOR_ALPHA?3:2;
       uint8_t row[480];
       for(unsigned y=0;y<r->header.h;y++){
          assert(lv_img_decoder_read_line(&ds,0,y,r->header.w,row)==LV_RES_OK);
          assert(!memcmp(row,r->data+y*r->header.w*p,r->header.w*p));lines++;
          for(unsigned x=0;x<r->header.w;x++){
             unsigned n=(r->header.w-x+1)/2;
             assert(lv_img_decoder_read_line(&ds,x,y,n,row)==LV_RES_OK);
             assert(!memcmp(row,r->data+(y*r->header.w+x)*p,n*p));
          }
       }
       lv_img_decoder_close(&ds);
       for(unsigned j=0;j<sizeof(cases)/sizeof(cases[0]);j++){
          lv_obj_set_pos(img,cases[j][0],cases[j][1]);
          lv_obj_set_style_img_opa(img,cases[j][2],0);
          lv_obj_set_style_img_recolor(img,lv_color_hex(0xe650bd),0);
          lv_obj_set_style_img_recolor_opa(img,cases[j][3],0);
          lv_obj_add_flag(img,LV_OBJ_FLAG_HIDDEN);refresh(d,scr);memcpy(ref,frame,sizeof(ref));
          lv_obj_clear_flag(img,LV_OBJ_FLAG_HIDDEN);lv_img_set_src(img,r);refresh(d,scr);
          assert(memcmp(ref,frame,sizeof(ref))!=0);memcpy(ref,frame,sizeof(ref));
          lv_img_set_src(img,c);refresh(d,scr);assert(!memcmp(ref,frame,sizeof(ref)));count++;
       }
       printf("R07_LVGL_IMAGE_PASS %s lines=%u render_cases=4\n",items[k].name,r->header.h);
    }
    printf("R07_LVGL_RENDER_PASS images=6 rows=%u clipped_read_cases=%u frame_comparisons=%u framebuffer_bytes=%zu\n",lines,143*lines,count,sizeof(frame));
    return 0;
}
