#include "pad.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static void expect(chr_pad_report r, uint8_t b,uint8_t x,uint8_t y){
    assert(r.bytes[0]==b && r.bytes[1]==x && r.bytes[2]==y);
}
int main(void) {
    chr_pad_session s={0};
    expect(chr_pad_current(&s,0),0,0,0);
    assert(!chr_pad_sample(&s,0x208,0));
    chr_pad_set_session(&s,true,true);
    expect(chr_pad_current(&s,0),0,0,0);
    assert(chr_pad_sample(&s,0x208,10));
    expect(chr_pad_current(&s,10),1,0,0);
    expect(chr_pad_current(&s,110),1,0,0);
    expect(chr_pad_current(&s,111),0,0,0);
    expect(chr_pad_current(&s,9),0,0,0);
    assert(!chr_pad_sample(&s,0x208,9));
    expect(chr_pad_current(&s,10),0,0,0);
    assert(chr_pad_sample(&s,0x20f,20));
    expect(chr_pad_current(&s,20),15,0,0);
    assert(chr_pad_sample(&s,0x230,21));
    expect(chr_pad_current(&s,21),0,127,129);
    assert(chr_pad_sample(&s,0x2c0,22));
    expect(chr_pad_current(&s,22),0,129,127);
    assert(chr_pad_sample(&s,0x2f0,23));
    expect(chr_pad_current(&s,23),0,0,0);
    assert(chr_pad_sample(&s,0x008,24));
    expect(chr_pad_current(&s,24),0,0,0);
    assert(chr_pad_sample(&s,0x308,25));
    expect(chr_pad_current(&s,25),0,0,0);
    assert(!chr_pad_sample(&s,0x400,26));
    expect(chr_pad_current(&s,26),0,0,0);
    assert(chr_pad_sample(&s,0x208,27));
    chr_pad_set_session(&s,true,false);
    expect(chr_pad_current(&s,27),0,0,0);
    assert(!chr_pad_sample(&s,0x208,28));
    chr_pad_set_session(&s,true,true);
    expect(chr_pad_current(&s,28),0,0,0);
    assert(chr_pad_sample(&s,0x204,29));
    expect(chr_pad_current(&s,29),2,0,0);
    chr_pad_set_session(&s,false,true);
    expect(chr_pad_current(&s,29),0,0,0);
    puts("PASS: sample validity, freshness, neutral, explicit enable, disconnect/reconnect and menu gate");
    chr_pad_set_session(&s,true,true);
    for(unsigned raw=0;raw<1024;raw++){
        assert(chr_pad_sample(&s,raw,100+raw));
        chr_pad_report r=chr_pad_current(&s,100+raw);
        unsigned b=0;int x=0,y=0;
        if((raw&0x300)==0x200){
            if(raw&8)b|=1;
            if(raw&4)b|=2;
            if(raw&2)b|=4;
            if(raw&1)b|=8;
            x=127*((!!(raw&32))-(!!(raw&64)));
            y=127*((!!(raw&128))-(!!(raw&16)));
        }
        expect(r,(uint8_t)b,(uint8_t)x,(uint8_t)y);
        assert((r.bytes[0]&0xf0)==0);
    }
    puts("PASS: exhaustive 1024 physical status combinations; 3-byte report, no menu leakage");
    return 0;
}
