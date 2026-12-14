"""Analyse an ensemble_mcc_v31.py run.
Usage: python analysis_mcc_v31.py mcc_200ns_200e_v31_c2m1450
Writes <tag>_analysis/: mcc_summary.png, mcc_summary.json, ionization_radial.csv"""
import sys, os, glob, json
import numpy as np
import h5py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TAG = sys.argv[1]
OUT, RES = f"{TAG}_output", f"{TAG}_analysis"
os.makedirs(RES, exist_ok=True)
man = json.load(open(f"{TAG}_manifest.json"))
N, DT = man["N_E"], man["DT"]
me_c2 = 9.1093837139e-31 * 299792458.0**2
e = 1.602176634e-19


def species(fname, name):
    """dict of 1-D arrays (x, y, z, px, py, pz, id, extra scalars) for one species, + time [s]."""
    out = {}
    with h5py.File(fname, "r") as h:
        it = list(h["data"].keys())[0]; g = h["data"][it]
        t = g.attrs["time"] * g.attrs["timeUnitSI"]
        if "particles" not in g or name not in g["particles"]:
            return out, t
        sp = g["particles"][name]
        def comp(rec, c):
            o = sp[rec][c]
            return o[()] if isinstance(o, h5py.Dataset) else np.full(len(sp["id"][()]), o.attrs["value"])
        if "id" not in sp or len(np.atleast_1d(sp["id"][()])) == 0:
            return out, t
        out["id"] = np.atleast_1d(sp["id"][()])
        for c in "xyz":
            off = comp("positionOffset", c) if "positionOffset" in sp else 0.0
            out[c] = np.atleast_1d(comp("position", c) + off)
            if "momentum" in sp:
                out["p" + c] = np.atleast_1d(comp("momentum", c))
        for k in ("stepScraped", "timeScraped"):
            if k in sp:
                o = sp[k]; out[k] = np.atleast_1d(o[()] if isinstance(o, h5py.Dataset) else o.attrs["value"])
    return out, t


def ekin_eV(d):
    p2 = d["px"]**2 + d["py"]**2 + d["pz"]**2
    return (np.sqrt(p2 * 299792458.0**2 + me_c2**2) - me_c2) / e


# ---- particle counts over time ----
cnt = open(f"{OUT}/counts.txt").readline().strip("#\n").split()
col = {k.split("]")[1].split("(")[0]: i for i, k in enumerate(cnt)}
d = np.loadtxt(f"{OUT}/counts.txt")
t_ns = d[:, 1] * 1e9
n_el = d[:, col["electrons_macroparticles"]]
n_ion = d[:, col["ions_macroparticles"]] if "ions_macroparticles" in col else np.zeros_like(n_el)

# ---- scraped particles ----
scr = {"electrons": {}, "ions": {}}
for f in glob.glob(f"{OUT}/losses/particles_at_*/openpmd_*.h5"):
    wall = f.split("particles_at_")[1].split("/")[0]
    for s in scr:
        dd, _ = species(f, s)
        if dd:
            scr[s][wall] = dd
ions_scraped = sum(len(v["id"]) for v in scr["ions"].values())
ions_target = len(scr["ions"].get("zlo", {}).get("id", []))
el_target = len(scr["electrons"].get("zlo", {}).get("id", []))

# ---- snapshots ----
snaps = sorted(glob.glob(f"{OUT}/snap/openpmd_*.h5"))
first, _ = species(snaps[0], "electrons")
prim_ids = set(first["id"].tolist())
tE, Eprim, Eall, n_prim = [], [], [], []
for f in snaps:
    el, t = species(f, "electrons")
    if not el:
        continue
    E = ekin_eV(el); isp = np.isin(el["id"], list(prim_ids))
    tE.append(t * 1e9); Eall.append(E.mean())
    Eprim.append(E[isp].mean() if isp.any() else np.nan); n_prim.append(isp.sum())
ions_end, _ = species(snaps[-1], "ions")
el_end, _ = species(snaps[-1], "electrons")

ions_alive = int(n_ion[-1])
ions_created = ions_alive + ions_scraped
per_primary = ions_created / N
el_total = N + ions_created
el_alive = int(n_el[-1])
el_lost_other = el_total - el_alive - el_target

# ions created vs time = alive + scraped before t
ts_ion = np.concatenate([v["timeScraped"] for v in scr["ions"].values() if "timeScraped" in v]) * 1e9 \
    if any("timeScraped" in v for v in scr["ions"].values()) else np.array([])
created_t = n_ion + np.array([(ts_ion <= tt).sum() for tt in t_ns])

summ = dict(tag=TAG, primaries=N, t_end_ns=float(t_ns[-1]), pressure_Pa=man["pressure_Pa"],
            ionizations_total=int(ions_created), ionizations_per_primary=round(per_primary, 3),
            ions_hit_target=ions_target, ions_still_in_volume=ions_alive,
            electrons_in_volume_end=el_alive, primaries_in_volume_end=int(n_prim[-1]) if n_prim else None,
            electrons_back_to_target=el_target, electrons_lost_elsewhere=int(el_lost_other),
            mean_energy_primaries_end_eV=round(float(Eprim[-1]), 1) if Eprim else None)
json.dump(summ, open(f"{RES}/mcc_summary.json", "w"), indent=2)
print(f"=== {TAG}: {N} primaries, {man['pressure_Pa']} Pa Ar, {t_ns[-1]:.0f} ns")
print(f"ionizations: {ions_created}  = {per_primary:.2f} per primary electron")
print(f"ions: {ions_target} reached the target, {ions_alive} still in volume, {ions_scraped - ions_target} other walls")
print(f"electrons (primaries + ionization electrons = {el_total}): {el_alive} in volume, "
      f"{el_target} back to target, {el_lost_other} lost to walls")
if Eprim:
    print(f"primaries still in volume: {n_prim[-1]} / {N}, their mean energy {Eprim[-1]:.1f} eV")
for tt in (10, 50, 100, 200, 500, 1000, 2000, 3000):
    if tt <= t_ns[-1]:
        i = np.argmin(abs(t_ns - tt))
        print(f"   {t_ns[i]:7.0f} ns: ionizations/primary {created_t[i]/N:5.2f}   electrons in volume {int(n_el[i])}")

# ---- ionization map and radial profile (ions barely move: position ~ birth position) ----
rr = np.hypot(ions_end["x"], ions_end["y"]) * 1e3 if ions_end else np.array([])
zz = ions_end["z"] * 1e3 if ions_end else np.array([])
edges = np.arange(0, 76, 2.0)
near = zz < 10
hist, _ = np.histogram(rr[near], bins=edges)
area = np.pi * (edges[1:]**2 - edges[:-1]**2)            # mm^2
dens = hist / area
np.savetxt(f"{RES}/ionization_radial.csv", np.c_[edges[:-1], edges[1:], hist, dens], delimiter=",",
           header="r_min_mm,r_max_mm,ions_z_below_10mm,ions_per_mm2", comments="")

fig, ax = plt.subplots(2, 2, figsize=(13, 9))
ax[0, 0].plot(t_ns, created_t / N, label="ionizations per primary (cumulative)")
ax[0, 0].set(xlabel="time [ns]", ylabel="ionizations per primary electron", title="Ionization")
ax2 = ax[0, 0].twinx(); ax2.plot(t_ns, n_el, c="C1", lw=1, label="electrons in volume"); ax2.set_ylabel("electrons in volume")
ax[0, 0].grid(alpha=.3)
ax[0, 1].plot(tE, Eprim, label="primaries"); ax[0, 1].plot(tE, Eall, label="all electrons")
ax[0, 1].axhline(15.76, ls="--", c="gray", lw=1); ax[0, 1].text(tE[-1] if tE else 0, 17, "Ar ionization 15.76 eV", ha="right", fontsize=8)
ax[0, 1].set(xlabel="time [ns]", ylabel="mean kinetic energy [eV]", title="Electron energy", yscale="log"); ax[0, 1].legend(); ax[0, 1].grid(alpha=.3)
if len(rr):
    h = ax[1, 0].hist2d(rr, zz, bins=[np.arange(0, 76, 1.5), np.arange(0, 41, 1.0)], cmap="viridis")
    fig.colorbar(h[3], ax=ax[1, 0], label="ions per bin")
ax[1, 0].axvline(50, c="w", ls=":", lw=1)
ax[1, 0].set(xlabel="r [mm]", ylabel="z above target [mm]", title="Where ionization happens (ion positions at end)")
ax[1, 1].bar(edges[:-1] + 1, dens, width=1.8)
ax[1, 1].axvline(50, c="k", ls=":", lw=1)
ax[1, 1].set(xlabel="r [mm]", ylabel="ionizations per mm$^2$ (z < 10 mm)",
             title="Radial ionization density over the target (erosion-profile proxy)"); ax[1, 1].grid(alpha=.3)
fig.suptitle(f"{TAG}: V3.1, Ar {man['pressure_Pa']} Pa, 400 V / 1 mm sheath, test particles")
fig.tight_layout(); fig.savefig(f"{RES}/mcc_summary.png", dpi=110)
print(f"Saved {RES}/mcc_summary.png, mcc_summary.json, ionization_radial.csv")
