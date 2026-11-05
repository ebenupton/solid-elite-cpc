import sys
sys.argv=['x']
exec(open('x6z.py').read().split("if __name__=='__main__':")[0])
W_OPS={'STA','STX','STY','STZ','INC','DEC','ASL','LSR','ROL','ROR','TSB','TRB'}
rows=[]
for it in items:
    if it.kind!='I' or it.op not in W_OPS or it.val is None or it.mode in('acc','imp'): continue
    if it.val<LOWTOP or 0x4000<=it.val<0x7000 or it.val>=0xFC00: continue
    txt=stmt_operand(it)[3:].strip(); t=re.sub(r'\s*,\s*[XY]\s*$','',txt)
    # resolve map through label ident
    ids=ident_labels(t); mp=None
    for n in ids:
        c=P.labels.get(n)
        if c:
            best=min(c,key=lambda x:abs(x[2]-it.idx)); 
            if abs(best[1]-it.val)<300: mp=best[0]
    if mp is None: mp=owner(it,it.val)
    if mp is None: continue
    tt=cover[mp].get(it.val)
    if tt is None or tt.kind!='I': continue
    off=it.val-tt.addr
    rows.append((it,tt,off))
print(len(rows))
c=collections.Counter()
for w,t,off in rows:
    k='op0' if off==0 else ('rel' if t.mode=='rel' else 'ok')
    c[k]+=1
    if k!='ok': print(k,f'{w.map}:{w.addr:04X} {w.op} {stmt_operand(w)[:34]:34s} -> {t.map}:{t.addr:04X} {t.op} {t.arg} {t.labels}  prev: {items[w.idx-1].op} {stmt_operand(items[w.idx-1])[:24]}')
print(c)
# operand writes: which T kinds
print(collections.Counter((t.op,t.mode) for w,t,off in rows if off>0 and t.mode!='rel').most_common(40))
print('INDEXED SMC WRITERS')
seen=set()
for w,t,off in rows:
    if w.mode in('absx','absy','zpx','zpy') : print(f'{w.map}:{w.addr:04X} {w.op} {stmt_operand(w)[:40]:40s} -> {t.map}:{t.addr:04X} {t.op} {t.arg} off{off}')
