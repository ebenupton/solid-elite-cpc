import sys
from model import *
P=load()
def show(mp,a,b):
    for it in P.items:
        if it.map==mp and a<=it.addr<b:
            if it.labels: print('.'+' .'.join(it.labels))
            t=(it.text or '').split('\\')[0].strip()[:44]
            print(f'  {it.addr:04X} {it.op or "db":4s}{it.arg:14s} {t}')
for x in sys.argv[1:]:
    mp,r=x.split(':'); a,b=r.split('-'); print('==',x); show(mp,int(a,16),int(b,16))
