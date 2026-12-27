#include "rle.h"
#include "adapter.h"
#include "lvgl.h"
#if LV_COLOR_DEPTH != 16 || LV_COLOR_16_SWAP != 0
#error "R07 requires verified 16-bit unswapped RGB565 LVGL"
#endif
static bool get(const void *src,chr_rle *r,lv_img_header_t *h)
{
    if(lv_img_src_get_type(src)!=LV_IMG_SRC_VARIABLE)return false;
    const lv_img_dsc_t *img=src;
    unsigned cf=img->header.cf;
    if(cf!=LV_IMG_CF_RAW_CHROMA_KEYED && cf!=LV_IMG_CF_RAW_ALPHA)return false;
    if(!chr_rle_info(r,img->data,img->data_size)||r->w!=img->header.w||r->h!=img->header.h||
       r->bpp!=(cf==LV_IMG_CF_RAW_ALPHA?3:2))return false;
    *h=img->header;
    h->cf=cf==LV_IMG_CF_RAW_ALPHA?LV_IMG_CF_TRUE_COLOR_ALPHA:LV_IMG_CF_TRUE_COLOR_CHROMA_KEYED;
    return true;
}
static lv_res_t info(lv_img_decoder_t *d,const void *src,lv_img_header_t *h)
{
    (void)d;chr_rle r;
    return get(src,&r,h)?LV_RES_OK:LV_RES_INV;
}
static lv_res_t open_img(lv_img_decoder_t *d,lv_img_decoder_dsc_t *ds)
{
    (void)d;chr_rle r;
    if(!get(ds->src,&r,&ds->header)||!chr_rle_validate(&r))return LV_RES_INV;
    ds->img_data=NULL;ds->user_data=NULL;return LV_RES_OK;
}
static lv_res_t read_line(lv_img_decoder_t *d,lv_img_decoder_dsc_t *ds,lv_coord_t x,lv_coord_t y,lv_coord_t len,uint8_t *buf)
{
    (void)d;chr_rle r;lv_img_header_t h;
    if(x<0||y<0||len<=0||!get(ds->src,&r,&h)||x>=r.w||y>=r.h||len>r.w-x)return LV_RES_INV;
    return chr_rle_read(&r,(uint16_t)x,(uint16_t)y,(uint16_t)len,buf,(size_t)len*r.bpp)?LV_RES_OK:LV_RES_INV;
}
bool chr_r07_register_decoder(void)
{
    lv_img_decoder_t *d=lv_img_decoder_create();if(!d)return false;
    lv_img_decoder_set_info_cb(d,info);lv_img_decoder_set_open_cb(d,open_img);
    lv_img_decoder_set_read_line_cb(d,read_line);return true;
}
