#!/usr/bin/env python3
"""render BBC-layout mode1 buffers to PNG: bbcshot.py main.bin(0x3000 at 4000) out.png"""
import sys
from PIL import Image
def render(buf,out,base=0):
    pal={0:(0,0,0),1:(0,255,255),2:(255,0,255),3:(255,255,0)}
    im=Image.new('RGB',(256,192))
    px=im.load()
    for y in range(192):
        for c in range(64):
            b=buf[base+(y>>3)*512+c*8+(y&7)]
            for p in range(4):
                v=((b>>(7-p))&1)<<1|((b>>(3-p))&1)
                px[c*4+p,y]=pal[v]
    im=im.resize((768,576),Image.NEAREST); im.save(out)
if __name__=='__main__':
    render(open(sys.argv[1],'rb').read(),sys.argv[2],int(sys.argv[3],0) if len(sys.argv)>3 else 0)
