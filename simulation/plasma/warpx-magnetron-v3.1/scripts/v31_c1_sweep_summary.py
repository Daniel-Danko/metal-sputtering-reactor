"""Compare the V3.1 C1 sweep runs (C2 at a fixed ratio to C1): FEMM field metrics, coil power, WarpX confinement.
Usage: python v31_c1_sweep_summary.py [N_GYRO N_E]     (default 500 2000)
The C1 = 3000 At point is the fine-sweep run ensemble_<N_GYRO>g_<N_E>e_v31_c2m1450.
Writes v31_c1_sweep_summary.csv and v31_c1_sweep_summary.png."""
import sys, os, re, glob, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NG, NE = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("500", "2000")

# Coil heat at 80 C from the milestone winding table: C1 86 W at 3000 At (500 turns, 6.000 A),
# C2 91 W at 1800 At (377 turns, 4.775 A). P scales with I^2, i.e. with (At)^2 for a fixed winding.
P1 = lambda c1: 86.0 * (c1 / 3000.0) ** 2
P2 = lambda c2: 91.0 * (abs(c2) / 1800.0) ** 2

def runs():
    out = [(3000, -1450, "magnetron_v31_c2m1450_summary.txt", f"ensemble_{NG}g_{NE}e_v31_c2m1450")]
    for f in glob.glob("magnetron_v31_c1p*_c2*_summary.txt"):
        s = re.search(r"magnetron_v31_(c1p(\d+)_c2([mp])(\d+))_summary", f)
        if not s:
            continue
        c1 = int(s.group(2)); c2 = -int(s.group(4)) if s.group(3) == "m" else int(s.group(4))
        out.append((c1, c2, f, f"ensemble_{NG}g_{NE}e_v31_{s.group(1)}"))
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
    N = n[0]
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
    p = n[-1] / N
    return dict(t=t, frac=n / N, surv_100ns=at(100), surv_end=p, err_end=np.sqrt(p * (1 - p) / N),
                t_end_ns=t[-1], target_face=rec / N, box_wall=1 - p - rec / N, **band)

rows, curves = [], []
for c1, c2, fs, tag in runs():
    if not os.path.exists(fs):
        continue
    e = ensemble(tag); m = femm(fs)
    if e is None:
        print(f"C1 = {c1}: FEMM done, ensemble {tag} missing"); continue
    # gyroradius of a 400 eV electron (full sheath energy, all perpendicular) in the racetrack field
    rg = 9.109e-31 * np.sqrt(2 * 400 * 1.602e-19 / 9.109e-31) / (1.602e-19 * m["B_par_mT"] * 1e-3) * 1e3
    curves.append((c1, e["t"], e["frac"]))
    rows.append(dict(C1_At=c1, C2_At=c2, P_C1_W=P1(c1), P_C2_W=P2(c2), P_total_W=P1(c1) + P2(c2),
                     rgyro_400eV_mm=rg, **m, **{k: v for k, v in e.items() if k not in ("t", "frac")}))

if not rows:
    sys.exit("no finished runs found")
keys = list(rows[0].keys())
with open("v31_c1_sweep_summary.csv", "w") as fh:
    fh.write(",".join(keys) + "\n")
    for r in rows:
        fh.write(",".join(f"{r.get(k, np.nan):.4g}" for k in keys) + "\n")

print(f"V3.1 C1 sweep (C2/C1 fixed), ensembles {NG} gyro x {NE} e")
print(f"{'C1':>5} {'C2':>6} {'P tot':>6} | {'race r':>7} {'B_par':>7} {'r_g':>6} {'return':>6} {'null':>6} {'steel':>6} | "
      f"{'end':>12} {'axis':>6} {'core':>6} {'edge':>6} {'tgt':>5} {'wall':>5}")
for r in rows:
    print(f"{r['C1_At']:5d} {r['C2_At']:6d} {r['P_total_W']:5.0f}W | {r['r_race_mm']:6.1f}mm {r['B_par_mT']:5.1f}mT "
          f"{r['rgyro_400eV_mm']:4.1f}mm {r['return_frac']:6.3f} {r['null_mm']:5.1f}mm {r['steel_T']:5.2f}T | "
          f"{100*r['surv_end']:5.1f}+-{100*r['err_end']:.1f}% {100*r.get('axis_0_8mm',np.nan):5.1f}% "
          f"{100*r.get('core_8_48mm',np.nan):5.1f}% {100*r.get('edge_48_52mm',np.nan):5.1f}% "
          f"{100*r['target_face']:4.1f}% {100*r['box_wall']:4.1f}%")

c = [r["C1_At"] for r in rows]
fig, ax = plt.subplots(1, 3, figsize=(17, 4.8))
for c1, t, f in curves:
    ax[0].plot(t, 100 * f, label=f"C1 = {c1} At")
ax[0].set(xlabel="time [ns]", ylabel="electrons in volume [%]", title="Survival vs C1", ylim=(0, 105))
ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)

a1 = ax[1]; a1b = a1.twinx()
a1.errorbar(c, [100 * r["surv_end"] for r in rows], yerr=[100 * r["err_end"] for r in rows],
            fmt="o-", c="C0", capsize=3, label="all electrons")
for k, lab, col in (("core_8_48mm", "launched 8-48 mm", "C2"), ("edge_48_52mm", "launched 48-52 mm (edge)", "C3"),
                    ("axis_0_8mm", "launched 0-8 mm (axis)", "C4")):
    a1.plot(c, [100 * r.get(k, np.nan) for r in rows], "o--", c=col, ms=4, label=lab)
a1b.plot(c, [r["P_total_W"] for r in rows], "s:", c="0.4", label="coil heat C1+C2 [W]")
a1.set(xlabel="C1 [At]  (C2 = -0.483 x C1)", ylabel="still in volume at end [%]",
       title="Trapping and coil power", ylim=(0, 105)); a1b.set_ylabel("coil heat at 80 C [W]")
h1, l1 = a1.get_legend_handles_labels(); h2, l2 = a1b.get_legend_handles_labels()
a1.legend(h1 + h2, l1 + l2, fontsize=8, loc="lower right"); a1.grid(alpha=.3)

a2 = ax[2]; a3 = a2.twinx()
a2.plot(c, [r["B_par_mT"] for r in rows], "o-", c="C0", label="B parallel at racetrack [mT]")
a2.plot(c, [r["r_race_mm"] for r in rows], "s-", c="C1", label="racetrack r [mm]")
a3.plot(c, [r["steel_T"] for r in rows], "^-", c="C3", label="max |B| in steel [T]")
a3.axhline(1.5, c="C3", ls=":", lw=1); a3.text(c[0], 1.51, "steel 1008 knee ~1.5 T", color="C3", fontsize=8)
a2.set(xlabel="C1 [At]", title="FEMM field metrics"); a3.set_ylabel("max |B| in steel [T]")
h1, l1 = a2.get_legend_handles_labels(); h2, l2 = a3.get_legend_handles_labels()
a2.legend(h1 + h2, l1 + l2, fontsize=8, loc="upper left"); a2.grid(alpha=.3)
fig.suptitle("Magnetron V3.1 - C1 sweep at C2/C1 = -1450/3000 (collisionless test electrons, 400 V / 1 mm sheath)")
fig.tight_layout(); fig.savefig("v31_c1_sweep_summary.png", dpi=120)
print("Saved v31_c1_sweep_summary.csv and v31_c1_sweep_summary.png")
