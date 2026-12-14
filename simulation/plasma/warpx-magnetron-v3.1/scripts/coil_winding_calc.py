import math
rho20,alpha=1.724e-8,0.00393
coils={"C1 (Primary)":dict(ri=17,ro=39,h=28,NI=3000),"C2 (Secondary)":dict(ri=55,ro=70,h=32,NI=1800)}
wires={0.80:0.884,1.00:1.093,1.12:1.217,1.25:1.351}  # nominal: grade-2 max OD (IEC 60317-0-1)
for cn,c in coils.items():
  print("\n",cn,f"r {c['ri']}-{c['ro']} mm, h {c['h']} mm, area {(c['ro']-c['ri'])*c['h']} mm2, NI {c['NI']} At")
  for d,do in wires.items():
    tpl=math.floor(c['h']/do); lay=math.floor((c['ro']-c['ri'])/do); N=tpl*lay
    L=sum(tpl*2*math.pi*(c['ri']+do*(k+0.5)) for k in range(lay))*1e-3
    A=math.pi*(d*1e-3)**2/4; I=c['NI']/N
    R20=rho20*L/A; R80=R20*(1+alpha*60)
    print(f"  wire {d:.2f} (OD {do}) : {tpl} t/layer x {lay} layers = {N} turns | I = {I:.3f} A | J = {I/(A*1e6):.2f} A/mm2 | L = {L:.0f} m | R20 {R20:.2f} ohm R80 {R80:.2f} | V80 {I*R80:.1f} V | P80 {I*I*R80:.1f} W")
