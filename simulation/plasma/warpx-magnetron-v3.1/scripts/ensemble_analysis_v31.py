"""
Analyse an ensemble_confinement.py run: survival curve, where electrons are lost,
and trapping probability versus launch radius.

Usage:  python ensemble_analysis.py ensemble_50g_300e 2>&1 | tee ensemble_50g_analysis.log
Writes PNGs + CSVs into <tag>_analysis/.
"""
import sys, os, glob, json
import numpy as np
import h5py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TAG = sys.argv[1] if len(sys.argv) > 1 else "ensemble_50g_300e"
OUT, RES = f"{TAG}_output", f"{TAG}_analysis"
os.makedirs(RES, exist_ok=True)
man = json.load(open(f"{TAG}_manifest.json"))
L = np.load(f"{TAG}_launch.npz")
N, TG = man["N_E"], man["T_GYRO_REF"]


def rec(obj):
    return obj.attrs["value"] if isinstance(obj, h5py.Group) else obj[()]


def read_species(fname):
    """Return dict of 1-D arrays for every record/component of the electron species."""
    out = {}
    with h5py.File(fname, "r") as h:
        it = list(h["data"].keys())[0]
        g = h["data"][it]
        parts = g["particles"]
        if not len(parts):
            return out, g.attrs["time"] * g.attrs["timeUnitSI"]
        sp = parts[list(parts.keys())[0]]
        for name, obj in sp.items():
            if isinstance(obj, h5py.Dataset):
                out[name] = np.atleast_1d(obj[()])
            elif "value" in obj.attrs:
                out[name] = np.atleast_1d(obj.attrs["value"])
            else:
                for comp, d in obj.items():
                    out[f"{name}_{comp}"] = np.atleast_1d(rec(d))
        t = g.attrs["time"] * g.attrs["timeUnitSI"]
    return out, t


# ---- map WarpX ids -> launch rows (ids are assigned in list order) ----
snaps = sorted(glob.glob(f"{OUT}/snap/openpmd_*.h5"))
s0, _ = read_species(snaps[0])
id_sorted = np.sort(s0["id"])
assert len(id_sorted) == N, f"expected {N} electrons at t=0, found {len(id_sorted)}"
row_of = {int(i): k for k, i in enumerate(id_sorted)}

# ---- survival curve ----
d = np.loadtxt(f"{OUT}/survivors.txt")
t_ns, n_alive = d[:, 1] * 1e9, d[:, 3]
alive_final = set()
sl, _ = read_species(snaps[-1])
if "id" in sl:
    alive_final = {row_of[int(i)] for i in sl["id"]}

# ---- losses ----
fate = np.array(["alive"] * N, dtype=object)
loss_rows = []
for kind in ["eb", "zlo", "zhi", "xlo", "xhi", "ylo", "yhi"]:
    for f in glob.glob(f"{OUT}/losses/particles_at_{kind}/openpmd_*.h5"):
        sp, _ = read_species(f)
        if "id" not in sp:
            continue
        x = sp["position_x"] + sp.get("positionOffset_x", 0)
        y = sp["position_y"] + sp.get("positionOffset_y", 0)
        z = sp["position_z"] + sp.get("positionOffset_z", 0)
        step = sp.get("stepScraped", np.full(len(sp["id"]), np.nan))
        for k, i in enumerate(sp["id"]):
            r = np.hypot(x[k], y[k]) * 1e3
            zz = z[k] * 1e3
            if kind == "zlo":
                where = "target face"
            elif kind == "eb":
                where = "shield" if man.get("shield") else ("inner pole" if r < 30 else "outer rim")
            else:
                where = f"box wall ({kind})"
            row = row_of[int(i)]
            fate[row] = where
            loss_rows.append((row, where, r, zz, step[k] * man["DT"] * 1e9))

n_lost_rec = len(loss_rows)
unaccounted = [k for k in range(N) if fate[k] == "alive" and k not in alive_final]
for k in unaccounted:
    fate[k] = "box wall (not recorded)"

print(f"=== {TAG}: {N} electrons, {man['MAX_STEPS']} steps = {man['MAX_STEPS']*man['DT']*1e9:.0f} ns "
      f"= {man['MAX_STEPS']*man['DT']/TG:.0f} reference gyro-periods")
print(f"Still in volume at end: {len(alive_final)} ({100*len(alive_final)/N:.1f}%)   "
      f"recorded losses: {n_lost_rec}   unrecorded losses: {len(unaccounted)}")
for w in sorted(set(fate)):
    print(f"   {w:22s} {np.sum(fate == w):5d}  ({100*np.mean(fate == w):5.1f}%)")

# survival milestones and late-time loss rate
print("\nSurvival:")
for tt in [5, 10, 20, 50, 100, 200, 500, 1000, 1200]:
    if tt <= t_ns[-1]:
        i = np.argmin(abs(t_ns - tt))
        print(f"   {t_ns[i]:7.1f} ns ({t_ns[i]*1e-9/TG:6.1f} gyro): {int(n_alive[i]):4d}  ({100*n_alive[i]/N:5.1f}%)")
late = t_ns > 20
if late.sum() > 10 and n_alive[late][-1] > 0:
    k, b = np.polyfit(t_ns[late], np.log(n_alive[late]), 1)
    tau = -1 / k if k < 0 else np.inf
    print(f"Late-time (t > 20 ns) exponential loss time: {tau:.0f} ns = {tau*1e-9/TG:.0f} gyro-periods")

# ---- trapping vs launch radius ----
r0 = L["r0"] * 1e3
bins = np.arange(0, 54, 4)
print("\nFraction still in volume vs launch radius:")
rows = []
for a, b in zip(bins[:-1], bins[1:]):
    sel = (r0 >= a) & (r0 < b)
    if sel.any():
        frac = np.mean([k in alive_final for k in np.where(sel)[0]])
        rows.append((a, b, sel.sum(), frac))
        print(f"   r0 {a:3.0f}-{b:3.0f} mm: n={sel.sum():3d}  trapped {100*frac:5.1f}%  " + "#" * int(round(frac * 40)))
np.savetxt(f"{RES}/trapping_vs_r0.csv", np.array(rows), delimiter=",",
           header="r0_min_mm,r0_max_mm,n,trapped_fraction", comments="")
with open(f"{RES}/losses.csv", "w") as fh:
    fh.write("launch_row,where,r_mm,z_mm,t_loss_ns,r0_mm,E0_eV\n")
    for row, w, r, zz, tl in loss_rows:
        fh.write(f"{row},{w},{r:.3f},{zz:.3f},{tl:.3f},{r0[row]:.3f},{L['E0_eV'][row]:.3f}\n")

# ---- plots ----
fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
ax[0].plot(t_ns * 1e-9 / TG, 100 * n_alive / N)
ax[0].set(xlabel="time [reference gyro-periods, 2.4 ns]", ylabel="electrons in volume [%]",
          title="Survival", ylim=(0, 105))
ax[0].grid(alpha=.3)
lr = np.array([(r, zz) for _, w, r, zz, _ in loss_rows]) if loss_rows else np.zeros((0, 2))
cols = {"target face": "C0", "inner pole": "C3", "outer rim": "C2"}
for w, cl in cols.items():
    s = [k for k, (_, ww, *_r) in enumerate(loss_rows) if ww == w]
    if s:
        ax[1].scatter(lr[s, 0], lr[s, 1], s=8, c=cl, label=f"{w} ({len(s)})")
ax[1].set(xlabel="r [mm]", ylabel="z [mm]", title="Where electrons are absorbed")
ax[1].legend(fontsize=8); ax[1].grid(alpha=.3)
if rows:
    rr = np.array(rows)
    ax[2].bar((rr[:, 0] + rr[:, 1]) / 2, 100 * rr[:, 3], width=3.6)
ax[2].axvline(30, ls="--", c="k", lw=1, label="racetrack, Bz=0 (r~30 mm)")
ax[2].set(xlabel="launch radius r0 [mm]", ylabel="still in volume at end [%]",
          title="Trapping vs launch radius", ylim=(0, 105))
ax[2].legend(fontsize=8); ax[2].grid(alpha=.3)
fig.suptitle(f"{TAG}  (B-only Ansys field + 400 V / 1 mm sheath, collisionless)")
fig.tight_layout()
fig.savefig(f"{RES}/confinement_summary.png", dpi=130)
print(f"\nSaved {RES}/confinement_summary.png, trapping_vs_r0.csv, losses.csv")
