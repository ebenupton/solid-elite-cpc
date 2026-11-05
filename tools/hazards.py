from model import *
import re,collections
its,secs=items()
code=collections.defaultdict(dict)
for i in its:
    if i.kind=='I':
        for k in range(len(i.bytes)): code[i.map][i.addr+k]=i
def amode(i):
    a=i.arg
    return a
HW=collections.Counter(); OS=collections.Counter(); smc=[]; ind=[]; stk=collections.Counter(); 
vis={'M':['M','WS'],'WS':['M']}
for i in its:
    if i.kind!='I': continue
    a=i.arg
    m=re.match(r'^&([0-9A-F]+)',a) 
    if i.op in('PHA','PLA','PHP','PLP','PHX','PHY','PLX','PLY','TSX','TXS','RTI'): stk[i.op]+=1
    if i.op=='JMP' and a.startswith('('): ind.append(i)
    if m:
        v=int(m[1],16)
        if len(m[1])==4 and v>=0xFC00 and v<0xFF00: HW[(i.op,hex(v))]+=1
        if v>=0xFF00 and i.op in('JSR','JMP'): OS[(i.op,hex(v),i.map)]+=1
        if len(m[1])==4 and v>=0xF000 and i.op not in('JSR','JMP') and v>=0xFF00: HW[(i.op,hex(v))]+=1
        # smc: writes to code
        if i.op in('STA','STX','STY','STZ','INC','DEC','ASL','LSR','ROL','ROR','TSB','TRB'):
            for mp in code:
                if v in code[mp]:
                    t=code[mp][v]
                    # same-map or M
                    if mp==i.map or mp=='M' or (mp in('A','B5','B5d') and i.map in('A','B5','B5d')) or (mp in('B7','B7c') and i.map in('B7','B7c')) or (mp=='B4' and i.map in('M','B4')):
                        smc.append((i,t,v-t.addr))
print('HW',sorted(HW.items(),key=lambda x:x[0][1]))
print('OS',sorted(OS.items()))
print('stack',stk)
print('JMP ind',[(x.map,hex(x.addr),x.arg,x.text[:40]) for x in ind])
print('SMC writes',len(smc))
tg=collections.Counter((t.map,t.addr,t.op,t.arg.split(',')[0][:1]=='#' ,off) for i,t,off in smc)
print('distinct smc targets',len(tg))
k=collections.Counter((t.op,'imm' if t.arg.startswith('#') else 'mem',off) for i,t,off in smc)
print(k.most_common(50))
