from step_inventory_lib import load
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
rows = load("REACTOR_ATACHMENT_ASSEMBLY_v3.step")
nm = lambda p: p.split(" / ")[-1]
def bb(s):
    b = Bnd_Box(); BRepBndLib.Add_s(s, b, True); return [round(v, 2) for v in b.Get()]
for p, s in rows:
    if "Hex" not in p and "Countersunk" not in p:
        g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g)
        print(f"{nm(p):45s} bbox {bb(s)}  V {g.Mass()/1e3:.1f} cm3", flush=True)
get = lambda k: [(p, s) for p, s in rows if k in p]
ring = get("Grounding")
mag = [(p, s) for p, s in rows if "REACTOR_ASSEMBLY_3.1V" in p]
wall = get("Reactor_Wall:")[0][1]
def dist(a, b):
    d = BRepExtrema_DistShapeShape(a, b); d.Perform(); return d.Value()
def ovl(a, b):
    c = BRepAlgoAPI_Common(a, b); c.Build(); g = GProp_GProps(); BRepGProp.VolumeProperties_s(c.Shape(), g); return g.Mass()
print("--- ring")
for pr, r in ring:
    print("ring to wall", round(dist(r, wall), 3), " overlap", round(ovl(r, wall), 2), flush=True)
    for k in ("Insulator_Inside", "Insulator_Outside"):
        for p, s in get(k): print(f"ring to {nm(p)}: {dist(r, s):.2f} mm, overlap {ovl(r, s):.1f} mm3", flush=True)
    seen = set()
    for p, s in mag:
        n = nm(p).split(":")[0]
        if n in seen and "Countersunk" in n: continue
        seen.add(n)
        print(f"ring to {nm(p)[:45]}: {dist(r, s):.2f} mm", flush=True)
print("--- magnetron to wall / insulators")
for p, s in mag:
    if "Countersunk" in p or "Hex" in p: continue
    dw = dist(wall, s)
    if dw < 5: print(f"{nm(p)} to wall {dw:.2f}", flush=True)
for k in ("Insulator_Inside", "Insulator_Outside"):
    for pk, ins in get(k):
        for p, s in mag:
            if "Countersunk" in p or "Hex" in p: continue
            d = dist(ins, s)
            if d < 3: print(f"{nm(pk)} to {nm(p)}: {d:.2f}  overlap {ovl(ins, s):.1f}", flush=True)
