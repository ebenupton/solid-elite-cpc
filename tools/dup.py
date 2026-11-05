#!/usr/bin/env python3
"""Copy the shared block from image 0 into image 1 (same addresses)."""
import sys,re
o=sys.argv[1]+'/'
n=None
for l in open(o+'hooks.txt'):
    if l.startswith('ZDUP '): n=int(l.split()[1],16)-0x4000
a=open(o+'seg3.bin','rb').read(); b=bytearray(open(o+'seg6.bin','rb').read())
assert not any(b[:n]),'image 1 head not empty'
b[:n]=a[:n]; open(o+'seg6.bin','wb').write(b); print('shared block',n)
