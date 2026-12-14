import sys, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from step_inventory_lib import load
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
rows = load(sys.argv[1])
pln = gp_Pln(gp_Pnt(0, 0, 0), gp_Dir(0, 1, 0))   # XZ plane through the axis
segs = {}
for path, shape in rows:
    if "Bolt" in path or "Hex" in path: continue
    print("section", path, flush=True)
    sec = BRepAlgoAPI_Section(shape, pln); sec.Build()
    ex = TopExp_Explorer(sec.Shape(), TopAbs_EDGE)
    while ex.More():
        c = BRepAdaptor_Curve(TopoDS.Edge_s(ex.Current()))
        d = GCPnts_QuasiUniformDeflection(c, 0.02)
        pts = np.array([[d.Value(i).X(), d.Value(i).Z()] for i in range(1, d.NbPoints() + 1)])
        segs.setdefault(path, []).append(pts); ex.Next()
np.save("section_xz.npy", {k: v for k, v in segs.items()}, allow_pickle=True)
def short(p): return p.split(" / ")[-1].split(":")[0]
cols = {}
cmap = plt.cm.tab20
fig, axs = plt.subplots(1, 2, figsize=(18, 8), gridspec_kw=dict(width_ratios=[1.6, 1]))
for ax, (xl, zl) in zip(axs, (((-160, 160), (95, 165)), ((35, 135), (125, 162)))):
    for i, (p, ss) in enumerate(segs.items()):
        n = short(p)
        if n not in cols: cols[n] = cmap(len(cols) % 20)
        for s in ss: ax.plot(s[:, 0], s[:, 1], "-", color=cols[n], lw=1.2)
    ax.set(xlim=xl, ylim=zl, aspect="equal", xlabel="x [mm]", ylabel="z [mm]"); ax.grid(alpha=.3)
from matplotlib.lines import Line2D
axs[0].legend([Line2D([], [], color=c) for c in cols.values()], list(cols.keys()), fontsize=8, loc="lower left", ncol=2)
fig.tight_layout(); fig.savefig("section_xz.png", dpi=110)
# print section vertices summary for the insulators, target, body near the target
for p, ss in segs.items():
    n = short(p)
    if any(k in n for k in ("Insulator", "Target", "Wall:", "body", "Primary_Cooler", "Reactor_Wall")):
        a = np.vstack(ss); a = a[a[:, 0] > 0]
        print(n, "x>0 extents: x", a[:, 0].min().round(2), a[:, 0].max().round(2), " z", a[:, 1].min().round(2), a[:, 1].max().round(2))
