# mkstart.py kz.json out [F-extra labels...]: a hand-built start: the game cluster in bank 4, the frame cluster with the
# pinned raster in bank 7, LM_282B and the cold code in banks 5/6 (first fit decreasing)
import json,sys
D=json.load(open(sys.argv[1])); U=D['units']
l2u={l:i for i,u in enumerate(U) for l in u['labs']}
G='LM_25C9 LM_297C LM_2FCF gmsfs2 LB4_A99A LB4_BB80 LM_27D0 LB4_A001 LB4_9DB2 LB4_BD52 LB4_892A LB4_A43B LM_7E8E LM_7FDC LB4_A5B8 LB4_A2DE LB4_A715 LM_7A09 LB4_99FC LB7_B806 LB4_823F LB4_BC1C LB4_9487 LB4_9D6A LB4_B83A LB4_BC05'.split()
F='LB4_BAD5 LB5d_8150 LB6_8DC1 LB6_886D LB6_8915'.split()+sys.argv[3:]
us=[None]*len(U)
for i,u in enumerate(U):
    if u['pin']==3: us[i]=3
for l in F:
    if l in l2u: us[l2u[l]]=3
for l in G:
    if l in l2u and us[l2u[l]] is None: us[l2u[l]]=0
fill=[0,0,0,0]
for i,u in enumerate(U):
    if us[i] is not None: fill[us[i]]+=u['sz']
if 'LM_282B' in l2u: us[l2u['LM_282B']]=2; fill[2]+=U[l2u['LM_282B']]['sz']
for i in sorted(range(len(U)),key=lambda i:-U[i]['sz']):
    if us[i] is not None: continue
    s=min((1,2,0),key=lambda s:fill[s]); us[i]=s; fill[s]+=U[i]['sz']
print('fill',fill)
open(sys.argv[2],'w').write(''.join(f"{U[i]['n']} {us[i]}\n" for i in range(len(U))))
