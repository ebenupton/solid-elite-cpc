import re,subprocess,os,sys
B='/Users/ebenupton/elite_cpc/build/z/'
SJ=__import__('os').environ.get('SJASMPLUS','/Users/ebenupton/lander_cpc/tools/bin/sjasmplus')
ms='M B4 B7c HZ B5 B5d B7 A B6'.split()
defs={}
txt={}
for m in ms:
    t=open(B+m+'.asm').read(); txt[m]=t
    defs[m]=set(re.findall(r'^([LO][A-Za-z0-9]+_[0-9A-F]{4})\b',t,re.M))
alld=set().union(*defs.values())
tot=0
for m in ms:
    used=set(re.findall(r'\b([LO][A-Za-z0-9]+_[0-9A-F]{4})\b',txt[m]))
    ext=used-defs[m]
    miss=ext-alld
    extra=set(re.findall(r'\b(z[a-z_0-9]+)\b',txt[m]))
    with open(B+m+'_t.asm','w') as f:
        for e in sorted(ext): f.write(f'{e} EQU 0\n')
        for e in sorted(extra): f.write(f'{e} EQU 0\n')
        f.write(' ORG 0\n'+txt[m]+'\nENDL_:\n')
    r=subprocess.run([SJ,'--nologo','--msg=err','--raw='+B+m+'.bin',B+m+'_t.asm'],capture_output=True,text=True)
    n=os.path.getsize(B+m+'.bin') if os.path.exists(B+m+'.bin') else -1
    print(m,n,'missing',len(miss),list(miss)[:6], (r.stdout+r.stderr)[:300].replace('\n',' | '))
    tot+=n
print('total',tot)
