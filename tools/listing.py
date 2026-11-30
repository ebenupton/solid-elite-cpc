"""Parse BeebAsm -v listing into sections with banks. Returns list of items."""
import re
import os
R=os.environ.get('ELITE_SHARED','/Users/ebenupton/elite_cpc_up/')+'solid-elite-bbc-master/'
ins=re.compile(r'^\s+([0-9A-F]{4})\s+((?:[0-9A-F]{2} ?)+?)\s*(?:\s([A-Z]{3})\b(.*))?$')
lab=re.compile(r'^\.(\S+)')
def regions():
    """which mapping a listing line belongs to: by landmark strings"""
    pass
def parse(path=R+'3-assembled-output/compile.txt'):
    out=[];
    for i,l in enumerate(open(path,errors='replace')):
        l=l.rstrip('\n')
        m=lab.match(l)
        if m: out.append(('L',i,m[1])); continue
        m=ins.match(l)
        if m:
            a=int(m[1],16); b=bytes.fromhex(m[2].replace(' ',''))
            out.append(('I' if m[3] else 'D',i,a,b,m[3],(m[4] or '').strip()))
    return out
