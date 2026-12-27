#include "md_hat.h"
bool chr_r09b_hat_from_pad(chr_pad_report in,chr_r09b_hat_report *out) {
    if(!out)return false;
    out->bytes[0]=0;out->bytes[1]=8;
    if((in.bytes[0]&0xf0) || (in.bytes[1]!=0 && in.bytes[1]!=0x7f && in.bytes[1]!=0x81) ||
        (in.bytes[2]!=0 && in.bytes[2]!=0x7f && in.bytes[2]!=0x81)) return false;
    int x=in.bytes[1]==0x7f?1:(in.bytes[1]==0x81?-1:0);
    int y=in.bytes[2]==0x7f?1:(in.bytes[2]==0x81?-1:0);
    static const uint8_t hat[][3]={{7,0,1},{6,8,2},{5,4,3}};
    out->bytes[0]=in.bytes[0];
    out->bytes[1]=hat[y+1][x+1];
    return true;
}
