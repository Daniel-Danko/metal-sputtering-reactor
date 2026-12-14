import math, re
lines=[l.strip() for l in open('/mnt/user-data/uploads/68620d00-Sketch1.dxf')]
pairs=list(zip(lines[0::2],lines[1::2]))
ents=[];cur=None
inent=False
for c,v in pairs:
    if c=='2' and v=='ENTITIES': inent=True; continue
    if not inent: continue
    if c=='0':
        if cur: ents.append(cur)
        if v=='ENDSEC': cur=None; break
        cur={'type':v,'x':[],'y':[],'flag':0}
    elif cur is not None:
        if c in('10','11'): cur['x'].append(float(v))
        elif c in('20','21'): cur['y'].append(float(v))
        elif c=='70': cur['flag']=int(v)
segs=[]
for e in ents:
    P=list(zip(e['x'],e['y']))
    if e['type']=='LINE': segs.append((P[0],P[1]))
    elif e['type']=='LWPOLYLINE':
        for i in range(len(P)-1): segs.append((P[i],P[i+1]))
        if e['flag']&1: segs.append((P[-1],P[0]))
R=lambda p:(round(p[0]+0.0,4)+0.0,round(p[1],4)+0.0)
clip=[]
for a,b in segs:
    a,b=R(a),R(b)
    if a[0]<-1e-6 and b[0]<-1e-6: continue
    if a[0]<-1e-6 or b[0]<-1e-6:
        if a[0]<0: a,b=b,a
        t=a[0]/(a[0]-b[0]); b=R((0.0,a[1]+t*(b[1]-a[1])))
    if abs(a[0])<1e-6: a=(0.0,a[1])
    if abs(b[0])<1e-6: b=(0.0,b[1])
    if a!=b: clip.append((a,b))
# extra construction: plasma box, source box, axis
ZT=52.0; RB,ZB=75.0,ZT+85; RS,ZS=110.0,-15.0; ZC=60.0
extra=[((50,ZT),(RB,ZT)),((RB,ZT),(RB,ZB)),((RB,ZB),(0,ZB)),((RB,ZT),(RS,ZT)),((RS,ZT),(RS,ZS)),((RS,ZS),(0,ZS)),((0,ZC-300),(0,ZC+300))]
clip+= [(R(a),R(b)) for a,b in extra]
nodes=sorted(set([p for s in clip for p in s]))
def onseg(p,a,b):
    if p==a or p==b: return False
    cr=(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
    L=math.hypot(b[0]-a[0],b[1]-a[1])
    if abs(cr)/L>1e-5: return False
    d=(p[0]-a[0])*(b[0]-a[0])+(p[1]-a[1])*(b[1]-a[1])
    return 1e-9<d<L*L-1e-9
final=set()
for a,b in clip:
    pts=[p for p in nodes if onseg(p,a,b)]
    pts=sorted([a,b]+pts,key=lambda p:(p[0]-a[0])**2+(p[1]-a[1])**2)
    for i in range(len(pts)-1):
        s=tuple(sorted([pts[i],pts[i+1]]))
        if s[0]!=s[1]: final.add(s)
final=sorted(final)
print(len(segs),'raw ->',len(final),'segments,',len({p for s in final for p in s}),'nodes')
import json; json.dump(final,open('segs.json','w'))
