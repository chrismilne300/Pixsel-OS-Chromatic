#!/usr/bin/env python3
"""Original SM83 CRC-16/XMODEM checker of 512 payload + 2 trailer bytes.
Input HL points at completed 514-byte WRAM buffer, DE computed CRC, A status.
No external I/O; physical transport must independently supply both trailer bytes."""
def make_crc_checker():
    out=bytearray();labels={};branches=[]
    def emit(*v):out.extend(v)
    def label(n):labels[n]=len(out)
    def jr(op,n):emit(op,0);branches.append((len(out)-1,n))
    emit(0x11,0,0,0x01,0,2)
    label("byte")
    emit(0x2a,0xaa,0x57,0xc5,0x06,8)
    label("bit")
    emit(0xcb,0x23,0xcb,0x12)
    jr(0x30,"no_xor")
    emit(0x7a,0xee,0x10,0x57,0x7b,0xee,0x21,0x5f)
    label("no_xor")
    emit(0x05);jr(0x20,"bit")
    emit(0xc1,0x0b,0x78,0xb1);jr(0x20,"byte")
    emit(0x2a,0xba);jr(0x20,"bad")
    emit(0x7e,0xbb);jr(0x20,"bad")
    emit(0xaf,0xc9)
    label("bad");emit(0x3e,1,0xc9)
    for i,n in branches:
        d=labels[n]-(i+1); assert -128<=d<=127;out[i]=d&255
    return bytes(out)
