#!/usr/bin/env python3
"""rebase_infra.py TREE: the rebase's switches (idempotent): ovr.py's O() honours tools/rebase_off.json and drops bad
ranges, the frame wrappers do too, link.py skips the files in tools/rebase_skip.txt."""
import sys
T=sys.argv[1].rstrip('/')+'/'
def sub(f,a,b):
    t=open(T+f).read()
    if b in t: return
    assert a in t,(f,a[:60]); open(T+f,'w').write(t.replace(a,b,1))
sub('tools/ovr.py',"def O(mp,a,b,t=''): OV[(mp,a)]=(b,t)\n","""import json as _json
# rebase: overrides whose 6502 range changed upstream are switched off here until rewritten (rebase_text.py writes
# the list; delete an entry once its override matches the new source)
_OFF={(m,a) for m,a,*_ in _json.load(open(ROOT+'tools/rebase_off.json'))}
def _okr(mp,a,b):
    if a not in at[mp] or b<=a: return False
    if b in at[mp]: return True
    k=max(k for k in at[mp] if k<b); return at[mp][k].addr+len(at[mp][k].bytes)==b
def O(mp,a,b,t=''):
    if (mp,a) in _OFF: return
    if not _okr(mp,a,b):
        print('REBASE-OFF bad range',mp,hex(a),hex(b),sys._getframe(1).f_code.co_filename.split('/')[-1],sys._getframe(1).f_lineno); return
    OV[(mp,a)]=(b,t)
""")
sub('tools/ovr.d/60_frame.py',"    assert (mp,a) in _fz_items and (mp,b) in _fz_items, ('fz override bounds',mp,hex(a),hex(b))\n",
    "    if (mp,a) in _OFF: return\n    if not ((mp,a) in _fz_items and (mp,b) in _fz_items): print('REBASE-OFF wrapper bounds',mp,hex(a),hex(b)); return\n")
sub('tools/ovr.d/61_frame2.py',"    assert (mp,a) in _gz_items and (mp,b) in _gz_items, ('gz override bounds',mp,hex(a),hex(b))\n",
    "    if (mp,a) in _OFF: return\n    if not ((mp,a) in _gz_items and (mp,b) in _gz_items): print('REBASE-OFF wrapper bounds',mp,hex(a),hex(b)); return\n")
sub('tools/link.py',"for f_ in sorted(glob.glob(ROOT+'tools/ovr.d/*.py')): exec(compile(open(f_).read(),f_,'exec'))",
"""_skip=set(open(ROOT+'tools/rebase_skip.txt').read().split()) if os.path.exists(ROOT+'tools/rebase_skip.txt') else set()
for f_ in sorted(glob.glob(ROOT+'tools/ovr.d/*.py')):
    if os.path.basename(f_) in _skip: continue      # rebase: whole files against changed upstream code, off until rewritten
    exec(compile(open(f_).read(),f_,'exec'))""")
# the new layout: BBC workspace ends at &1F1E (WS_END), COLD_END% = &A4FF, STLZT (a page) at &1E00
sub('tools/link_tail.py',' ORG 0x1F13',' ORG 0x1F1E')
sub('tools/link_tail.py',"loadmap.append('rt.bin 0 7955')","loadmap.append('rt.bin 0 7966')")
sub('tools/link_tail.py',"it.val==0xA828 and","it.val==[a for m,a,_ in P.labels['LL5']][0] and")
sub('tools/x6z.py','LOWTOP=0x1F13','LOWTOP=0x1F1E')
sub('tools/x6z.py','(0x1F13,0x3FFF)','(0x1F1E,0x3FFF)')
sub('tools/x6z.py','(0x8000,0xA3A8)','(0x8000,0xA4FE)')
sub('tools/x6z.py','(0xA3A9,0xBFFF)','(0xA4FF,0xBFFF)')
sub('tools/x6z.py','v<0xA3A9','v<0xA4FF')
t=open(T+'emu/cpce.c').read(); open(T+'emu/cpce.c','w').write(t.replace('0x1F13','0x1F1E'))
sub('tools/link.py','AREAS=[[0x8000,0xBF80,[]]','AREAS=[[0x8000,0xC000,[]]')
sub('tools/link.py',',[0x1E00,0x1F10,[]]','')
sub('tools/link.py','    if c.addr in(0xBA38,0x8F40,0xBF40) and not getattr(c,\'force\',False): return False\n',
 '    if c.addr in(0xBA38,0x8F40,0xBF40) and not getattr(c,\'force\',False): return False\n'
 '    if c.mp=="B5" and 0xA0C0<=c.addr<=0xA9C0 and (c.addr&255)==0xC0 and not getattr(c,"force",False): return False   # rebase: star tables r_s0y..r_s1b, compiled users only for now\n'
 '    if (c.mp,c.addr)==("B6",0x9AE8) and not getattr(c,"force",False): return False   # FC_ face tables: compiled code only, no page arithmetic\n')
for f in ('tools/link.py','tools/kzpart.py'):
    sub(f,"key=lambda c:(0 if getattr(c,'runv',False) else 1 if isal(c) else 2,-c.size)",
          "key=lambda c:(0 if getattr(c,'runv',False) else 1 if isal(c) and c.size>=256 else 2 if c.size>=1024 else 3 if isal(c) else 4,-c.size)")
sub('tools/kzpart.py',"        if not ok: return False\n    return True",
 "        if not ok:\n            if os.environ.get('KZDUMP'): print('  FITFAIL',c.mp,hex(c.addr),c.size,'al' if isal(c) else '','free',sorted((hex(a),b-a) for a,b in fr))\n            return False\n    return True")
