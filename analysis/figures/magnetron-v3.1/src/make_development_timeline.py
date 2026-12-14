import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle
DARK, GREY, LIGHT = "#1f2937", "#9ca3af", "#e5e7eb"
OK, FAIL, PROG, NEXT = "#16a34a", "#dc2626", "#2563eb", "#9ca3af"
plt.rcParams.update({"font.family": "DejaVu Sans"})
stages = ["Magnetic design", "FEMM / Maxwell\nfield", "WarpX electron\ntrapping", "Coil\noptimization",
          "Argon collisions\n(MCC)", "Grounded\nshield", "Self-consistent\ndischarge (RZ)", "Prototype &\nexperiment"]
# status per version: 'ok', 'fail', 'prog', 'next', None (not reached)
rows = [
 ("V1", "Field did not form\na usable trap",
  ["ok", "fail"] + [None]*6, {1: "field not suitable"}),
 ("V2", "Field solved, but\nelectrons escape",
  ["ok", "ok", "fail"] + [None]*5, {2: "2.0 % trapped"}),
 ("V3.1", "Current design",
  ["ok", "ok", "ok", "ok", "ok", "ok", "prog", "next"],
  {1: "FEMM ≈ Maxwell\n(0.9 mT RMS)", 2: "87.6 % trapped", 3: "C1 +3000 / C2 −1450 At\n94.1 % trapped",
   4: "13.6 ions per e⁻\ngroove at r ≈ 31 mm", 5: "no effect on trap", 6: "ignites by itself\nrun in progress", 7: "next"}),
]
col = {"ok": OK, "fail": FAIL, "prog": PROG, "next": NEXT}
fig, ax = plt.subplots(figsize=(15, 6.4))
X = [1.0 + 1.55*i for i in range(len(stages))]; Y = {0: 3.6, 1: 2.25, 2: 0.9}
ax.set_xlim(-0.9, X[-1]+0.95); ax.set_ylim(0.05, 4.75); ax.axis("off")
for x, s in zip(X, stages):
    ax.text(x, 4.42, s, ha="center", va="center", fontsize=9.5, color=DARK, fontweight="bold")
    ax.plot([x, x], [0.45, 4.1], color=LIGHT, lw=1, zorder=0)
for i, (name, note, st, labels) in enumerate(rows):
    y = Y[i]
    ax.add_patch(FancyBboxPatch((-0.85, y-0.42), 1.25, 0.84, boxstyle="round,pad=0.02,rounding_size=0.12",
                 fc="#eff6ff" if name == "V3.1" else "#f3f4f6", ec="none"))
    ax.text(-0.22, y+0.16, name, ha="center", va="center", fontsize=17, fontweight="bold", color=DARK)
    ax.text(-0.22, y-0.2, note, ha="center", va="center", fontsize=7.6, color="#4b5563", wrap=True)
    last = max(k for k, v in enumerate(st) if v)
    for k in range(last):
        nxt = st[k+1]
        ax.plot([X[k]+0.2, X[k+1]-0.2], [y, y], color=col[nxt] if nxt in ("ok", "fail") else GREY,
                lw=3 if nxt in ("ok", "fail") else 2, ls="-" if nxt in ("ok", "fail") else (0, (3, 2)), zorder=1)
    for k, v in enumerate(st):
        if not v: continue
        x = X[k]
        if v == "ok":
            ax.scatter(x, y, s=620, c=OK, edgecolors="white", linewidths=2, zorder=3); ax.text(x, y, "✓", ha="center", va="center", color="white", fontsize=13, fontweight="bold", zorder=4)
        elif v == "fail":
            ax.scatter(x, y, s=620, c=FAIL, edgecolors="white", linewidths=2, zorder=3); ax.text(x, y, "✕", ha="center", va="center", color="white", fontsize=13, fontweight="bold", zorder=4)
        elif v == "prog":
            ax.plot(x, y, "o", ms=24, mfc=PROG, mec=PROG, mew=2.5, fillstyle="left", markerfacecoloralt="white", zorder=3)
        else:
            ax.scatter(x, y, s=620, facecolors="white", edgecolors=NEXT, linewidths=2, linestyles="--", zorder=3)
        if k in labels and v != "next":
            c = FAIL if v == "fail" else (PROG if v == "prog" else "#374151")
            ax.text(x, y-0.36, labels[k], ha="center", va="top", fontsize=7.6, color=c, fontweight="bold" if v == "fail" else "normal")
# legend
lx = 1.0
for c, t, kind in [(OK, "passed", "ok"), (FAIL, "failed – design stopped here", "fail"), (PROG, "in progress", "prog"), (NEXT, "planned", "next")]:
    if kind == "next": ax.scatter(lx, -0.25, s=120, facecolors="white", edgecolors=c, linewidths=1.5, linestyles="--")
    elif kind == "prog": ax.plot(lx, -0.25, "o", ms=11, mfc=c, mec=c, fillstyle="left", markerfacecoloralt="white")
    else: ax.scatter(lx, -0.25, s=120, c=c)
    ax.text(lx+0.15, -0.25, t, va="center", fontsize=9, color="#4b5563"); lx += 0.6 + 0.085*len(t)
ax.text(-0.85, 4.95, "Magnetron development: each design version through the same test chain", fontsize=14, fontweight="bold", color=DARK, va="center")
ax.set_ylim(-0.5, 5.1)
fig.savefig("./00_development_timeline.png", dpi=220, bbox_inches="tight")
fig.savefig("./00_development_timeline.pdf", bbox_inches="tight")
