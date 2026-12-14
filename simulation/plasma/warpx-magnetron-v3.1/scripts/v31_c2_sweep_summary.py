"""Compare the V3.1 C2 sweep runs: FEMM field metrics + WarpX confinement.
Usage: python v31_c2_sweep_summary.py [N_GYRO N_E]     (default 500 500)
Writes v31_c2_sweep_summary.csv and v31_c2_sweep_summary.png."""
import sys, os, re, glob, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NG, NE = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("500", "500")

def runs():
    """(C2, femm summary file, ensemble tag) for every finished case, baseline -1800 included."""
    out = [(-1800, "magnetron_v31_fusion_ext_summary.txt", f"ensemble_{NG}g_{NE}e_v31")]
    for f in glob.glob("magnetron_v31_c2[mp]*_summary.txt"):
        s = re.search(r"magnetron_v31_(c2([mp])(\d+))_summary", f)
        c2 = -int(s.group(3)) if s.group(2) == "m" else int(s.group(3))
        out.append((c2, f, f"ensemble_{NG}g_{NE}e_v31_{s.group(1)}"))
    return sorted(out)

def femm(f):
    t = open(f).read()
    g = lambda p: float(re.search(p, t).group(1)) if re.search(p, t) else np.nan
    return dict(r_race_mm=g(r"r = ([\d.]+) mm, B_parallel"), B_par_mT=g(r"B_parallel = ([\d.]+) mT"),
                return_frac=g(r"r = 50 mm: ([\d.]+)"), null_mm=g(r"null .*?: ([\d.]+) mm"),
                steel_T=g(r"steel: ([\d.]+) T"))

def ensemble(tag):
    if not os.path.exists(f"{tag}_output/survivors.txt"):
        return None
    d = np.loadtxt(f"{tag}_output/survivors.txt"); t, n = d[:, 1] * 1e9, d[:, 3]
    N = n[0]; man = json.load(open(f"{tag}_manifest.json"))
    at = lambda tt: n[np.argmin(abs(t - tt))] / N
    rec = 0
    if os.path.exists(f"{tag}_analysis/losses.csv"):
        rec = sum(1 for _ in open(f"{tag}_analysis/losses.csv")) - 1
    band = {}
    if os.path.exists(f"{tag}_analysis/trapping_vs_r0.csv"):
        tv = np.atleast_2d(np.loadtxt(f"{tag}_analysis/trapping_vs_r0.csv", delimiter=",", skiprows=1))
        for name, lo, hi in (("axis_0_8mm", 0, 8), ("core_8_48mm", 8, 48), ("edge_48_52mm", 48, 52)):
            sel = (tv[:, 0] >= lo) & (tv[:, 1] <= hi)
            band[name] = np.sum(tv[sel, 2] * tv[sel, 3]) / max(np.sum(tv[sel, 2]), 1)
    return dict(t=t, frac=n / N, surv_100ns=at(100), surv_end=n[-1] / N, t_end_ns=t[-1],
                target_face=rec / N, box_wall=1 - n[-1] / N - rec / N, **band)

rows, curves = [], []
for c2, fs, tag in runs():
    if not os.path.exists(fs):
        continue
    e = ensemble(tag); m = femm(fs)
    if e is None:
        print(f"C2 = {c2}: FEMM done, ensemble {tag} missing"); continue
    curves.append((c2, e["t"], e["frac"]))
    rows.append(dict(C2_At=c2, **m, **{k: v for k, v in e.items() if k not in ("t", "frac")}))

if not rows:
    sys.exit("no finished runs found")
keys = list(rows[0].keys())
with open("v31_c2_sweep_summary.csv", "w") as fh:
    fh.write(",".join(keys) + "\n")
    for r in rows:
        fh.write(",".join(f"{r.get(k, np.nan):.4g}" for k in keys) + "\n")

print(f"V3.1 C2 sweep (C1 = +3000 At), ensembles {NG} gyro x {NE} e")
print(f"{'C2 [At]':>8} {'race r':>7} {'B_par':>6} {'return':>7} {'null':>6} {'steel':>6} | "
      f"{'@100ns':>7} {'end':>6} {'axis':>6} {'core':>6} {'edge':>6} {'tgt':>5} {'top/wall':>8}")
for r in rows:
    print(f"{r['C2_At']:8d} {r['r_race_mm']:6.1f}mm {r['B_par_mT']:5.1f}mT {r['return_frac']:7.3f} "
          f"{r['null_mm']:5.1f}mm {r['steel_T']:5.2f}T | {100*r['surv_100ns']:6.1f}% {100*r['surv_end']:5.1f}% "
          f"{100*r.get('axis_0_8mm',np.nan):5.1f}% {100*r.get('core_8_48mm',np.nan):5.1f}% "
          f"{100*r.get('edge_48_52mm',np.nan):5.1f}% {100*r['target_face']:4.1f}% {100*r['box_wall']:7.1f}%")

fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
for c2, t, f in curves:
    ax[0].plot(t, 100 * f, label=f"C2 = {c2} At")
ax[0].set(xlabel="time [ns]", ylabel="electrons in volume [%]", title="Survival vs C2", ylim=(0, 105))
ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
c = [r["C2_At"] for r in rows]
for k, lab in (("surv_end", "all"), ("core_8_48mm", "launched 8-48 mm"),
               ("edge_48_52mm", "launched 48-52 mm (edge)"), ("axis_0_8mm", "launched 0-8 mm (axis)")):
    ax[1].plot(c, [100 * r.get(k, np.nan) for r in rows], "o-", label=lab)
ax[1].set(xlabel="C2 [At]", ylabel="still in volume at end [%]", title="Trapping at the end of the run", ylim=(0, 105))
ax[1].legend(fontsize=8); ax[1].grid(alpha=.3)
a2 = ax[2]; a3 = a2.twinx()
a2.plot(c, [r["B_par_mT"] for r in rows], "o-", c="C0", label="B parallel at racetrack [mT]")
a2.plot(c, [r["null_mm"] for r in rows], "s-", c="C1", label="axis null height [mm]")
a3.plot(c, [r["return_frac"] for r in rows], "^-", c="C2", label="flux return at r=50 mm")
a2.set(xlabel="C2 [At]", title="FEMM field metrics"); a3.set_ylabel("flux return")
h1, l1 = a2.get_legend_handles_labels(); h2, l2 = a3.get_legend_handles_labels()
a2.legend(h1 + h2, l1 + l2, fontsize=8); a2.grid(alpha=.3)
fig.suptitle("Magnetron V3.1 - C2 sweep (C1 = +3000 At, collisionless test electrons, 400 V / 1 mm sheath)")
fig.tight_layout(); fig.savefig("v31_c2_sweep_summary.png", dpi=120)
print("Saved v31_c2_sweep_summary.csv and v31_c2_sweep_summary.png")
