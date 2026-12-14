import pickle, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
d = pickle.load(open("section_xz.pkl", "rb"))
def col(p):
    for k, c in (("Insulator", "#a16207"), ("Target", "#c2410c"), ("Primary_Cooler", "#d97706"), ("M6x25", "#dc2626"),
                 ("M8x45", "#7c3aed"), ("Reactor_Wall:", "#374151"), ("Pole", "#2563eb"), ("Secondary_Coil_3", "#059669"),
                 ("Magnetron_body", "#9ca3af")):
        if k in p: return c
    return "#d1d5db"
fig, ax = plt.subplots(figsize=(13, 6.2))
for p, s in d.items():
    if len(s): ax.add_collection(LineCollection(s, colors=[col(p)], lw=1.4))
ax.axhline(155.5, color="#c2410c", ls=":", lw=0.8)
notes = [
 (50.2, 155.3, "1  insulator touches the target edge:\n   no dark-space gap, flush with the face", (52, 159.5)),
 (60, 154.8, "2  lip overlaps the primary cooler\n   by 0.5 mm (2.8 cm³)", (30.5, 150.5)),
 (78, 156.3, "3  M6 heads (target potential, carbon steel)\n   pass through the lip, 1.1 mm proud", (84, 159.5)),
 (111, 147, "4  M8x45 3 mm longer than the\n   blind hole; blind hole = virtual leak", (117, 150.5)),
 (111, 132.5, "5  wall hole = bolt size:\n   no room for the rubber sleeve", (117, 128.5)),
]
for x, z, t, (tx, tz) in notes:
    ax.plot(x, z, "o", ms=9, mfc="none", mec="black", mew=1.2)
    ax.annotate(t, (x, z), (tx, tz), fontsize=9, va="center", arrowprops=dict(arrowstyle="-", lw=0.7))
ax.text(41, 156.1, "target face z = 155.5", color="#c2410c", fontsize=8)
ax.text(91, 141, "Reactor_Wall_Insulator_Inside", color="#a16207", fontsize=9)
ax.text(91, 132.2, "Reactor_Wall", color="#374151", fontsize=9)
ax.text(64, 150, "Primary_Cooler", color="#d97706", fontsize=9)
ax.set(xlim=(28, 150), ylim=(126, 162), aspect="equal", xlabel="r [mm]  (section y = 0)", ylabel="z [mm]")
ax.grid(alpha=0.25); ax.set_title("REACTOR_ATACHMENT_ASSEMBLY: review of the shield / insulator region", loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig("review_target_edge.png", dpi=130)
