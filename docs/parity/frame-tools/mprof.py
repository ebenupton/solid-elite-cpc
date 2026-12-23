import re,json,bisect,collections,glob,sys
B='/Users/ebenupton/elite_master_bp/build_bp/runs/p_s11/'
t=open(B+'3-assembled-output/symbols.txt').read().split('\n')
d={}
for l in t:
    if l.startswith('[{'): d={k:int(v) for k,v in re.findall(r"'([^']+)':(\d+)L",l)}
names=set()
MP=sys.argv[1] if len(sys.argv)>1 else 'B6'
FL={'A':['raster_poly','raster_line'],'B6':['frame','faces','light6','light','frame_cold','flare','flare6','hangar','finit','hangar6'],'B5':['raster','raster_disc2','raster_kept','raster_init','raster_lcold','raster_reset','raster_disc','raster_strips'],'B7':['merid','kept7','planet7']}
for f in [B+'1-source-files/main-sources/gfx-%s.asm'%x for x in FL[MP]]:
    for m in re.finditer(r'^\.([A-Za-z_][A-Za-z0-9_]*)',open(f,errors='replace').read(),re.M): names.add(m[1])
L=sorted((a,n) for n,a in d.items() if n in names and 0x8000<=a<0xC000)
P=json.load(open(B+'profile.json'))['scenarios']['flight']; it=P['iterations']
agg=collections.Counter()
for k,v in P['pcs'].items():
    m,a=k.split(':')
    if m!=(sys.argv[1] if len(sys.argv)>1 else 'B6'): continue
    a=int(a,16); i=bisect.bisect_right(L,(a,'~'))-1
    agg[L[i][1] if i>=0 else hex(a)]+=v
tot=0
for k,v in agg.most_common():
    print('%9.1f %s %04X'%(v/it/2,k,d.get(k,0))); tot+=v
print('total',tot/it/2)
