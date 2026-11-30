#!/usr/bin/env python3
"""live.py MAP:ADDRHEX [...]: registers/flags live after each RTS or at the address (what callers rely on)"""
import sys
sys.argv,args=sys.argv[:1],sys.argv[1:]
from x6z import *
liveness()
for a in args:
    mp,ad=a.split(':'); ad=int(ad,16)
    t=at[mp].get(ad)
    if t is None: print(a,'no instruction'); continue
    f=lambda v:''.join(n for b,n in((1,'A'),(2,'X'),(4,'Y'),(8,'C'),(16,'Z'),(32,'N')) if v&b)
    print(a,t.op,t.arg,'live_in',f(live_in[t.idx]),'live_out',f(live_out[t.idx]))
