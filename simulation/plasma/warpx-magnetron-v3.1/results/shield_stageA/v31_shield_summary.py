"""Compare V3.1 runs with and without the grounded shield (Stage A).
Usage: python v31_shield_summary.py [--suffix _c2m1450_shield]
Writes v31_shield_summary.txt and v31_shield_summary.png."""
import argparse, glob, json, os
import numpy as np, h5py
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_c2m1450_shield"); a = ap.parse_args()
BASE_T, SH_T = "ensemble_500g_2000e_v31_c2m1450", f"ensemble_500g_2000e_v31{a.suffix}"
BASE_M, SH_M = "mcc_800ns_200e_v31_c2m1450", f"mcc_400ns_200e_v31{a.suffix}"
T_CMP = 400.0   # ns, MCC comparison time

def surv(tag):
    d = np.loadtxt(f"{tag}_output/survivors.txt"); return d[:, 1] * 1e9, d[:, 3] / d[0, 3], int(d[0, 3])
def fates(tag):
    out = {}
    if os.path.exists(f"{tag}_analysis/losses.csv"):
        for line in open(f"{tag}_analysis/losses.csv").readlines()[1:]:
            w = line.split(",")[1]; out[w] = out.get(w, 0) + 1
    return out
def band(tag):
    return np.atleast_2d(np.loadtxt(f"{tag}_analysis/trapping_vs_r0.csv", delimiter=",", skiprows=1))
def _arr(sp, rec, comp=None):
    o = sp[rec] if comp is None else sp[rec][comp]
    if isinstance(o, h5py.Dataset):
        return np.atleast_1d(o[()])
    n = int(np.prod(o.attrs.get("shape", [0])))          # openPMD constant record
    return np.full(n, o.attrs.get("value", np.nan))
def scraped(tag, species, wall):
    rows = []
    for f in glob.glob(f"{tag}_output/losses/particles_at_{wall}/openpmd_*.h5"):
        with h5py.File(f) as h:
            g = h["data"][list(h["data"].keys())[0]]
            if "particles" not in g or species not in g["particles"]: continue
            sp = g["particles"][species]
            if "id" not in sp: continue
            ids = _arr(sp, "id")
            if len(ids) == 0: continue
            x, y, z = (_arr(sp, "position", c) for c in "xyz")
            t = _arr(sp, "timeScraped") if "timeScraped" in sp else np.full(len(ids), np.nan)
            rows.append(np.c_[np.hypot(x, y) * 1e3, z * 1e3, t * 1e9])
    return np.vstack(rows) if rows else np.zeros((0, 3))
def ion_count_at(tag, tt):
    cnt = open(f"{tag}_output/counts.txt").readline().strip("#\n").split()
    col = {k.split("]")[1].split("(")[0]: i for i, k in enumerate(cnt)}
    d = np.loadtxt(f"{tag}_output/counts.txt"); t = d[:, 1] * 1e9; i = np.argmin(abs(t - tt))
    scr = np.vstack([scraped(tag, "ions", w) for w in ("zlo", "zhi", "xlo", "xhi", "ylo", "yhi", "eb")])
    return d[i, col["ions_macroparticles"]] + np.sum(scr[:, 2] <= t[i] + 1e-6), d[i, col["electrons_macroparticles"]], t[i]

L = []
p = lambda s: (print(s), L.append(s))
p("=== Stage A: grounded shield (v3 ring r >= 60 mm, z 4.0-11.0 mm), C1 +3000 At, C2 -1450 At")
tb, fb, nb = surv(BASE_T); ts, fs, ns = surv(SH_T)
eb = scraped(SH_T, "electrons", "eb")
p(f"\nCollisionless trapping, 1200 ns:      no shield      with shield")
p(f"  trapped                             {100*fb[-1]:6.2f}%        {100*fs[-1]:6.2f}%   (+-{100*np.sqrt(fs[-1]*(1-fs[-1])/ns):.2f}%)")
for k in sorted(set(fates(BASE_T)) | set(fates(SH_T))):
    p(f"  {k:34s}  {100*fates(BASE_T).get(k,0)/nb:6.2f}%        {100*fates(SH_T).get(k,0)/ns:6.2f}%")
p(f"  box walls (not recorded)            {100*(1-fb[-1]-sum(fates(BASE_T).values())/nb):6.2f}%        {100*(1-fs[-1]-sum(fates(SH_T).values())/ns):6.2f}%")
if len(eb):
    p(f"  electrons on the shield: {len(eb)}, at r = {eb[:,0].min():.1f}-{eb[:,0].max():.1f} mm (median {np.median(eb[:,0]):.1f}), "
      f"z = {eb[:,1].min():.1f}-{eb[:,1].max():.1f} mm; median time {np.nanmedian(eb[:,2]):.0f} ns")
bb, bs = band(BASE_T), band(SH_T)
p("  trapped by launch radius (no shield / shield):  " + "  ".join(f"{lo:.0f}-{hi:.0f}: {100*f0:.0f}/{100*f1:.0f}" for (lo, hi, n, f0), f1 in zip(bb, bs[:, 3])))
if os.path.exists(f"{SH_M}_output/counts.txt"):
    ib, eb_n, t1 = ion_count_at(BASE_M, T_CMP); is_, es_n, t2 = ion_count_at(SH_M, T_CMP)
    ebm = scraped(SH_M, "electrons", "eb"); ibm = scraped(SH_M, "ions", "eb")
    p(f"\nMCC (Ar 0.5 Pa, 200 primaries) at {T_CMP:.0f} ns:    no shield      with shield")
    p(f"  ionizations per primary             {ib/200:6.2f}         {is_/200:6.2f}")
    p(f"  electrons in volume                 {eb_n:6.0f}         {es_n:6.0f}")
    p(f"  electrons / ions on the shield         -             {len(ebm)} / {len(ibm)}")
open("v31_shield_summary.txt", "w").write("\n".join(L) + "\n")

fig, ax = plt.subplots(1, 3, figsize=(17, 4.8))
ax[0].plot(tb[1:], 100 * fb[1:], c="#9ca3af", lw=2, label="no shield"); ax[0].plot(ts[1:], 100 * fs[1:], c="#2563eb", lw=2, label="with shield")
ax[0].set(xscale="log", xlabel="time [ns]", ylabel="trapped [%]", ylim=(80, 101), title="Survival"); ax[0].legend(); ax[0].grid(alpha=.3)
mid = (bb[:, 0] + bb[:, 1]) / 2
ax[1].bar(mid - 0.9, 100 * bb[:, 3], 1.8, color="#9ca3af", label="no shield"); ax[1].bar(mid + 0.9, 100 * bs[:, 3], 1.8, color="#2563eb", label="with shield")
ax[1].set(xlabel="launch radius [mm]", ylabel="trapped at 1200 ns [%]", title="Trapping by launch radius"); ax[1].legend(); ax[1].grid(alpha=.3, axis="y")
ax[2].add_patch(plt.Rectangle((60, 4), 20, 7, fc="#b4b2a9", ec="k", lw=.5)); ax[2].axhline(0, c="#c2410c")
if len(eb): ax[2].plot(eb[:, 0], eb[:, 1], "o", ms=3, c="#2563eb", label=f"{len(eb)} electrons on shield")
ax[2].set(xlim=(40, 80), ylim=(-1, 15), xlabel="r [mm]", ylabel="z [mm]", title="Where electrons hit the shield"); ax[2].legend(loc="upper left")
fig.suptitle("Magnetron V3.1 - Stage A: grounded shield (v3), C1 +3000 At, C2 -1450 At"); fig.tight_layout(); fig.savefig("v31_shield_summary.png", dpi=110)
print("Saved v31_shield_summary.txt and v31_shield_summary.png")
