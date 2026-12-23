#!/usr/bin/env python3
"""zfar.py PROF [OUT]: call/jump edge weights from a cpce profile, for the segment partitioner in link.py.
Writes lines 'count_per_iter caller_label target_label' (caller = last L/O label before the site, target = the
destination label with any F_ thunk prefix removed). Edges via zfw (cross-segment code stores) use the stored label.
Usage: cd emu && PROF=../build/prof.bin MAXS=4000 ./cpce ; cd ../tools && ELITE_ROOT=<tree>/ python3 zfar.py ../build/prof.bin
The output is merged with the existing tools/callw.txt (max of old and new), since edges made local by a new
partition still matter."""
import re,array,sys,os,collections
ROOT=os.environ.get('ELITE_ROOT','/Users/ebenupton/elite_cpc/')
a=array.array('I'); a.frombytes(open(sys.argv[1],'rb').read())
OUTF=sys.argv[2] if len(sys.argv)>2 else ROOT+'tools/callw.txt'
NIT=9937
LAB=re.compile(r'^[LO](?:M|B4|B7c|B7|B5d|B5|A|B6|HZ)_[0-9A-F]{4}$')
seg=-1; last=None; prevhl=None
E=collections.Counter()
INS=re.compile(r'\s*\d+\+?\s+([0-9A-F]{4})\s+((?:[0-9A-F]{2} )+)\s*(.*)$')
for l in open(ROOT+'build/out/elite.lst',errors='replace'):
    m=re.search(r'OUTPUT "(?:.*/)?(\w+)\.bin"',l)
    if m:
        n=m[1]; seg=int(n[3:]) if n.startswith('seg') else -1; last=None; continue
    if seg<0: continue
    m=re.match(r'\s*\d+\+?\s+([0-9A-F]{4})\s+([A-Za-z_][A-Za-z0-9_]*):',l)
    if m:
        # the caller: the last L/O label, or a platform (RTX) label, so RTX code is not charged to the M
        # routine placed before it
        # (Grind6: any stable label, hand-written override labels too: the caller's piece, so kzpart charges the
        # edge to the unit that holds the call site, not to the override's first L label's unit)
        if not re.match(r'(zs_\d|G\d+_|zd\d|zc\d|F_|zj\d+$|zq[SE]\d|kzg\d|kzt\d)',m[2]): last=m[2]     # (parity/layout: nor the link's own labels, zj<n> and the item marks: kzpart knows no unit by them, and their edges were dropped)
        continue
    m=INS.match(l)
    if not m or last is None: continue
    ad=int(m[1],16); ins=m[3].split(';')[0].strip()
    t=a[seg*65536+ad]
    if ins.startswith('LD HL,'): prevhl=ins[6:].strip()
    mm=re.match(r'(CALL|JP|JR)\s+(?:(NZ|Z|NC|C|PO|PE|P|M),)?(\w+)$',ins)
    if not mm and t:
        # self-modifying stores: LD (Oxx),A / LD (Oxx),HL ... (a cross-segment one costs a zfw call)
        # (and stores into code bytes, LD (0+(Lxx+0)),A: kzpart only keeps edges whose target is a code unit)
        mo=re.search(r'\b([LO](?:M|B4|B7c|B7|B5d|B5|A|B6|HZ)_[0-9A-F]{4})\b',ins.split(',')[0])
        if mo and ins.startswith('LD ('): E[(last,mo[1])]+=t/16/NIT
        continue
    if not t: continue
    op,cond,tg=mm[1],mm[2],mm[3]
    if (tg=='zfw' or re.match(r'zw\d+_\d+$',tg)) and prevhl:
        mz=re.search(r'\b([LO](?:M|B4|B7c|B7|B5d|B5|A|B6|HZ)_[0-9A-F]{4})\b',prevhl)
        tg=mz[1] if mz else prevhl
    if tg.startswith('F_'): tg=tg[2:]
    tg=re.sub(r'^G\d+_','',tg)          # a cross-segment call through the caller's own thunk
    tg=re.sub(r'^zd\d+_','',tg)         # a row-31 direct thunk zd<s>_<target>
    if re.match(r'(zc|kzt)\d+_\d+$',tg) and prevhl: tg=prevhl    # a row-31 pair thunk: LD HL,target : CALL zc<s>_<k> (and the one-site form LD HL,target : CALL/JP kzt<s>_<k>, parity/layout: its edges were lost once far)
    if not LAB.match(tg) and re.match(r'(zfar|zxl|zacc|zbit|zdrop|zfw|zjphl|zclv|zrun|zoscli|zbad|zs_|zirq|kz2)',tg): continue   # runtime
    cyc={'CALL':20,'JP':12,'JR':12}[op]
    E[(last,tg)]+=t/cyc/NIT
old={}
if os.path.exists(OUTF):
    for ln in open(OUTF):
        p=ln.split()
        if len(p)==3: old[(p[1],p[2])]=float(p[0])
for k,v in E.items(): old[k]=max(old.get(k,0),v)
with open(OUTF,'w') as f:
    for k,v in sorted(old.items(),key=lambda x:-x[1]):
        if v>=0.05 and k[0]!=k[1]: f.write(f'{v:.2f} {k[0]} {k[1]}\n')
print('edges',len(old),'written to',OUTF)
