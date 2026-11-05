#!/usr/bin/env python3
"""imgdsk.py BASE.dsk OUT.dsk seg.bin:track ... : write 16K images, 8 sectors (C1-C8) on each of 4 tracks."""
import sys
d=bytearray(open(sys.argv[1],'rb').read())
ext=d[:8]==b'EXTENDED'
nt=d[0x30]; 
def trackoff(t):
    o=0x100
    for i in range(t):
        o+=(d[0x34+i]*256 if ext else d[0x32]|d[0x33]<<8)
    return o
def sector(t,sid):
    o=trackoff(t); assert d[o:o+5]==b'Track',t
    n=d[o+0x15]; p=o+0x100
    for i in range(n):
        e=o+0x18+8*i
        sz=(d[e+6]|d[e+7]<<8) if ext else 128<<d[e+3]
        if d[e+2]==sid: return p
        p+=sz
    raise SystemExit(f'no sector {sid:x} on track {t}')
for a in sys.argv[3:]:
    f,t=a.split(':'); t=int(t); b=open(f,'rb').read().ljust(16384,b'\0')[:16384]
    for n in range(32):
        p=sector(t+n//8,0xC1+n%8); d[p:p+512]=b[n*512:n*512+512]
open(sys.argv[2],'wb').write(d)
