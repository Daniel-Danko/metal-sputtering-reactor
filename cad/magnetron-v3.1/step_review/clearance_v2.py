from step_inventory_lib import load
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
rows = load("REACTOR_ATACHMENT_ASSEMBLY_v2.step")
wall = [s for p, s in rows if p.endswith("Reactor_Wall:1")][0]
for p, s in rows:
    if "REACTOR_ASSEMBLY_3.1V" in p and "Hex" not in p:
        d = BRepExtrema_DistShapeShape(wall, s); d.Perform()
        msg = f"{p.split(' / ')[-1]:40s} min distance to wall {d.Value():6.2f} mm"
        if d.Value() < 1e-6:
            q = d.PointOnShape1(1); msg += f"  contact near r={(q.X()**2+q.Y()**2)**.5:.1f} z={q.Z():.1f}"
        print(msg, flush=True)
for nm in ("Insulator_Inside", "Insulator_Outside"):
    ins = [s for p, s in rows if nm in p][0]
    for p, s in rows:
        if p.endswith("Magnetron_body_3.1V:1") or p.endswith("Primary_Cooler_3.1V:1") or p.endswith("Target_V3.1:1") or "Countersunk" in p:
            d = BRepExtrema_DistShapeShape(ins, s); d.Perform()
            print(f"{nm} to {p.split(' / ')[-1]}: {d.Value():.2f} mm", flush=True)
