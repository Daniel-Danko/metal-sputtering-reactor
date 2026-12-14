import pickle, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
d = pickle.load(open("section_xz.pkl", "rb"))
short = lambda p: p.split(" / ")[-1].split(":")[0].replace("Hex Head Bolt JIS B 1180 - ", "").replace(" - C Steel 4.6 Plain", "")
names = sorted({short(p) for p in d})
cols = {n: plt.cm.tab20(i % 20) for i, n in enumerate(names)}
fig, axs = plt.subplots(2, 1, figsize=(16, 15), gridspec_kw=dict(height_ratios=[1, 1.1]))
for ax, (xl, zl) in zip(axs, (((-160, 160), (95, 165)), ((30, 135), (126, 160)))):
    for p, s in d.items():
        if len(s): ax.add_collection(LineCollection(s, colors=[cols[short(p)]], lw=1.3))
    ax.set(xlim=xl, ylim=zl, aspect="equal", xlabel="x [mm]", ylabel="z [mm]"); ax.grid(alpha=.3)
    ax.set_xticks(np.arange(xl[0], xl[1] + 1, 10 if xl[1] - xl[0] < 200 else 20))
from matplotlib.lines import Line2D
axs[0].legend([Line2D([], [], color=cols[n], lw=3) for n in names], names, fontsize=9, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.42))
axs[0].set_title("XZ section through the axis (y = 0)"); axs[1].set_title("zoom: target edge, shield/insulator, reactor wall")
fig.tight_layout(); fig.savefig("section_xz.png", dpi=100)
for p, s in d.items():
    n = short(p)
    if any(k in n for k in ("Insulator", "Target", "Reactor_Wall", "body", "Primary_Cooler")) and len(s):
        a = s.reshape(-1, 2); a = a[a[:, 0] > 0]
        print(f"{n:40s} x {a[:,0].min():7.2f}..{a[:,0].max():7.2f}  z {a[:,1].min():7.2f}..{a[:,1].max():7.2f}")
