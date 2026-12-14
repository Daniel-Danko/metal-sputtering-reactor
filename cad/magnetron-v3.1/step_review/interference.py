import sys, itertools
from step_inventory_lib import load
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
rows = load("REACTOR_ATACHMENT_ASSEMBLY.step")
sh = lambda p: p.split(" / ")[-1]
ins = [(p, s) for p, s in rows if "Insulator_Inside" in p]
others = [(p, s) for p, s in rows if any(k in p for k in ("Target", "Primary_Cooler", "M6x25", "Reactor_Wall:", "M8x45", "Insulator_Outside"))]
for (pa, a), (pb, b) in itertools.product(ins, others):
    c = BRepAlgoAPI_Common(a, b); c.Build()
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(c.Shape(), g)
    print(f"{sh(pa)} x {sh(pb)}: overlap {g.Mass():.2f} mm3", flush=True)
