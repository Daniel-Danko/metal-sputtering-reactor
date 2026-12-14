"""Presentation figures for the final Magnetron V3.1 configuration (C1 = +3000 At, C2 = -1450 At).
Usage: python3 make_figures_v31.py      -> figures_v31/*.png (220 dpi) and *.pdf (vector)
Needs numpy, matplotlib, h5py. Reads the FEMM grid, the WarpX ensemble, the MCC run and the sweeps."""
import os, glob, json
import numpy as np
import h5py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.patches import Rectangle, Circle

OUT = "figures_v31"; os.makedirs(OUT, exist_ok=True)
FLD = "magnetron_v31_c2m1450_grid.fld"
LINE = "magnetron_v31_c2m1450_line_z1.csv"
ENS = "ensemble_500g_2000e_v31_c2m1450"
V2 = "ensemble_500g_500e_v2"
MCC = "mcc_800ns_200e_v31_c2m1450"
R_RACE, R_TGT = 30.87, 50.0

ACC, GREY, DARK = "#2563eb", "#9ca3af", "#1f2937"
STEEL, COPPER, COIL, G10 = "#7b8794", "#c27c3e", "#d9a066", "#e8dcae"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10.5, "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.labelcolor": DARK, "axes.edgecolor": "#4b5563",
    "axes.spines.top": False, "axes.spines.right": False, "xtick.color": "#4b5563", "ytick.color": "#4b5563",
    "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 220, "savefig.bbox": "tight"})
CAPTION = "Magnetron V3.1 · C1 = +3000 At (6.00 A), C2 = −1450 At (3.85 A) · Ø100 mm Cu target"

def save(fig, name):
    fig.savefig(f"{OUT}/{name}.png"); fig.savefig(f"{OUT}/{name}.pdf"); plt.close(fig)
    print("saved", name)

# ---------------- data ----------------
def load_grid(f):
    d = np.loadtxt(f, comments="%")
    r, z = np.unique(d[:, 0]), np.unique(d[:, 2])
    Br = d[:, 3].reshape(len(r), len(z)); Bz = d[:, 5].reshape(len(r), len(z))
    return r, z, Br, Bz

def flux(r, Bz):
    """psi(r,z) = integral_0^r Bz r' dr'  (field lines = psi contours)."""
    f = Bz * r[:, None]
    return np.vstack([np.zeros((1, Bz.shape[1])), np.cumsum(0.5 * (f[1:] + f[:-1]) * np.diff(r)[:, None], axis=0)])

def species(fname, name):
    out = {}
    with h5py.File(fname, "r") as h:
        it = list(h["data"].keys())[0]; g = h["data"][it]
        t = g.attrs["time"] * g.attrs["timeUnitSI"]
        if "particles" not in g or name not in g["particles"]:
            return out, t
        sp = g["particles"][name]
        if "id" not in sp or len(np.atleast_1d(sp["id"][()])) == 0:
            return out, t
        out["id"] = np.atleast_1d(sp["id"][()])
        for c in "xyz":
            out[c] = np.atleast_1d(sp["position"][c][()])
            if "momentum" in sp:
                out["p" + c] = np.atleast_1d(sp["momentum"][c][()])
        if "timeScraped" in sp:
            out["timeScraped"] = np.atleast_1d(sp["timeScraped"][()])
    return out, t

def ekin_eV(d):
    mc2 = 9.1093837139e-31 * 299792458.0**2
    p2 = d["px"]**2 + d["py"]**2 + d["pz"]**2
    return (np.sqrt(p2 * 299792458.0**2 + mc2**2) - mc2) / 1.602176634e-19

def survival(tag):
    d = np.loadtxt(f"{tag}_output/survivors.txt")
    return d[:, 1] * 1e9, d[:, 3] / d[0, 3], int(d[0, 3])

def band(tag, lo, hi):
    tv = np.atleast_2d(np.loadtxt(f"{tag}_analysis/trapping_vs_r0.csv", delimiter=",", skiprows=1))
    s = (tv[:, 0] >= lo) & (tv[:, 1] <= hi)
    return np.sum(tv[s, 2] * tv[s, 3]) / max(np.sum(tv[s, 2]), 1)

r, z, Br, Bz = load_grid(FLD)
Bmag = np.hypot(Br, Bz) * 1e3
psi = flux(r, Bz)

def mirrored(a, sign=1.0):
    return np.vstack([sign * a[:0:-1], a])
rm = np.concatenate([-r[:0:-1], r])
psim, Bm, Bzm = mirrored(psi), mirrored(Bmag), mirrored(Bz)

def hardware(ax, labels=True):
    """Fusion section below the target face (assembly z - 52 mm), drawn on both sides of the axis."""
    parts = [  # r0, r1, z0, z1, colour, label
        (3, 16, -48, -8, STEEL, "pole"), (40, 50, -48, -8, STEEL, None), (16, 40, -48, -38, STEEL, None),
        (17, 39, -37, -9, COIL, "C1"), (55, 70, -46, -14, COIL, "C2"),
        (0, 60, -8, -3, "#d6b48a", None), (0, 50, -3, 0, COPPER, None)]
    for r0, r1, z0, z1, c, lab in parts:
        for s in (1, -1):
            x0 = r0 if s > 0 else -r1
            ax.add_patch(Rectangle((x0, z0), r1 - r0, z1 - z0, fc=c, ec="#374151", lw=0.6, zorder=3))
        if labels and lab:
            ax.text((r0 + r1) / 2, (z0 + z1) / 2, lab, ha="center", va="center", fontsize=9,
                    color="white" if c == STEEL else DARK, zorder=4, fontweight="bold")
    if labels:
        ax.text(-25, -5.5, "cooler", ha="center", va="center", fontsize=7.5, color=DARK, zorder=4)
        ax.text(25, -1.6, "Cu target", ha="center", va="center", fontsize=7.5, color="white", zorder=4)
    ax.add_patch(Rectangle((-3, -48), 6, 40, fc="#dbeafe", ec="none", zorder=3))   # water slot

# ---------- 1. field cross-section ----------
fig, ax = plt.subplots(figsize=(10, 8.2))
pc = ax.pcolormesh(rm, z, Bm.T, norm=LogNorm(4, 150), cmap="magma", shading="auto", rasterized=True)
lv = np.linspace(psim.min(), psim.max(), 34)[1:-1]
ax.contour(rm, z, psim.T, levels=lv, colors="white", linewidths=0.7, alpha=0.85, negative_linestyles="solid")
ax.contour(rm, z, Bzm.T, levels=[0], colors="#67e8f9", linewidths=1.3, linestyles="--")
hardware(ax)
iz = np.argmin(abs(Bz[0, 20:])) + 20
ax.plot(0, z[iz], "o", ms=7, mfc="none", mec="#67e8f9", mew=1.5, zorder=5)
ax.annotate(f"magnetic null\n{z[iz]:.0f} mm above target", (0, z[iz]), (16, z[iz] - 14), color="white", fontsize=9,
            arrowprops=dict(arrowstyle="-", color="white", lw=0.8))
for s in (1, -1):
    ax.plot(s * R_RACE, 1.0, marker="v", ms=8, color="#67e8f9", zorder=5)
ax.text(R_RACE + 4, 4, f"racetrack r = {R_RACE:.1f} mm\nB∥ = 60.7 mT", color="white", fontsize=9, va="bottom",
        bbox=dict(boxstyle="round,pad=0.3", fc="black", ec="none", alpha=0.65), zorder=6)
ax.text(-72, 86, "cyan dashed: B$_z$ = 0  ·  white: field lines", color="white", fontsize=9, va="top")
ax.set(xlim=(-75, 75), ylim=(-50, 90), aspect="equal", xlabel="r [mm]", ylabel="z above target face [mm]")
ax.set_title("Magnetic field of the final configuration", pad=26)
ax.text(0, 1.015, CAPTION + " · FEMM, Fusion section", transform=ax.transAxes, fontsize=9, color="#6b7280")
cb = fig.colorbar(pc, ax=ax, shrink=0.75, pad=0.02); cb.set_label("|B| [mT]")
cb.set_ticks([5, 10, 20, 50, 100]); cb.set_ticklabels(["5", "10", "20", "50", "100"])
save(fig, "01_field_cross_section")

# ---------- 2. field over the target ----------
L = np.loadtxt(LINE, delimiter=",", skiprows=1)
rl, bpar, bz = L[:, 0], np.abs(L[:, 1]) * 1e3, L[:, 2] * 1e3
fig, ax = plt.subplots(figsize=(9, 4.8))
ax.axvspan(0, R_TGT, color="#fde7d4", alpha=0.6, lw=0)
ax.text(1.5, 3, "target", color=COPPER, fontsize=9, va="bottom")
ax.axhline(0, color="#4b5563", lw=0.8)
ax.plot(rl, bpar, color=ACC, lw=2.2, label="B∥ (parallel to the target)")
ax.plot(rl, bz, color=GREY, lw=2.0, label="B$_z$ (normal to the target)")
ax.axvline(R_RACE, color=DARK, ls=":", lw=1)
ax.plot(R_RACE, np.interp(R_RACE, rl, bpar), "o", color=ACC, ms=7)
ax.annotate(f"racetrack: B$_z$ = 0 at r = {R_RACE:.1f} mm\nB∥ = {np.interp(R_RACE, rl, bpar):.1f} mT",
            (R_RACE, np.interp(R_RACE, rl, bpar)), (R_RACE + 4, 92), fontsize=9.5,
            arrowprops=dict(arrowstyle="-", color=DARK, lw=0.8))
ax.set(xlim=(0, 70), xlabel="r [mm]", ylabel="B [mT]", ylim=(-60, 120))
ax.legend(loc="lower left")
ax.set_title("Field 1 mm above the target face", pad=24)
ax.text(0, 1.03, CAPTION, transform=ax.transAxes, fontsize=9, color="#6b7280")
ax.grid(axis="y", alpha=0.25)
save(fig, "02_field_over_target")

# ---------- 3. electron confinement ----------
snaps = sorted(glob.glob(f"{ENS}_output/snap/openpmd_*.h5"), key=lambda f: int(f.split("_")[-1][:-3]))
end, tend = species(snaps[-1], "electrons")
x, y, zz = end["x"] * 1e3, end["y"] * 1e3, end["z"] * 1e3
rr = np.hypot(x, y)
fig, axs3 = plt.subplots(1, 3, figsize=(16.5, 5.9), layout="constrained")
fig.get_layout_engine().set(w_pad=0.2, wspace=0.08)
ax = axs3[0]
ax.add_patch(Circle((0, 0), R_TGT, fc="#fde7d4", ec=COPPER, lw=1.2))
sc = ax.scatter(x, y, c=zz, s=2.5, cmap="viridis_r", vmin=0, vmax=15, lw=0, alpha=0.9)
ax.add_patch(Circle((0, 0), R_RACE, fc="none", ec=DARK, ls=":", lw=1))
ax.set(xlim=(-58, 58), ylim=(-58, 58), aspect="equal", xlabel="x [mm]", ylabel="y [mm]")
ax.set_title(f"Seen from above: {len(x)} / 2000 trapped at {tend*1e9:.0f} ns", fontsize=11)
cb = fig.colorbar(sc, ax=ax, shrink=0.72, pad=0.03); cb.set_label("height above target [mm]")
ax = axs3[1]
tv = np.atleast_2d(np.loadtxt(f"{ENS}_analysis/trapping_vs_r0.csv", delimiter=",", skiprows=1))
mid = (tv[:, 0] + tv[:, 1]) / 2
ax.axvspan(0, R_TGT, color="#fde7d4", alpha=0.6, lw=0)
ax.bar(mid, 100 * tv[:, 3], width=(tv[:, 1] - tv[:, 0]) * 0.88, color=[ACC if f > 0.9 else "#93c5fd" for f in tv[:, 3]])
for m, f, n in zip(mid, tv[:, 3], tv[:, 2]):
    ax.text(m, 100 * f + 1.5, f"{100*f:.0f}", ha="center", fontsize=8, color=DARK)
ax.axvline(R_RACE, color=DARK, ls=":", lw=1); ax.text(R_RACE + 0.6, 108, "racetrack", fontsize=8.5)
ax.set(xlim=(0, 53), ylim=(0, 115), xlabel="launch radius r$_0$ [mm]", ylabel="trapped after 1200 ns [%]")
ax.set_box_aspect(1)
ax.set_title("Trapping by launch radius (4 mm bins)", fontsize=11)
ax.text(6, 50, "axis:\nfield lines\nrun to the null", fontsize=8, color="#4b5563", ha="center", va="bottom")
ax = axs3[2]
h = ax.hist2d(rr, zz, bins=[np.arange(0, 56, 1.0), np.arange(0, 31, 0.75)], cmap="Blues", norm=LogNorm(1, 200))
ax.contour(r, z, psi.T, levels=lv, colors="#9ca3af", linewidths=0.6, alpha=0.8, negative_linestyles="solid")
ax.set_box_aspect(1)
ax.axvline(R_TGT, color=COPPER, ls=":", lw=1)
ax.set(xlim=(0, 55), ylim=(0, 30), xlabel="r [mm]", ylabel="z above target [mm]")
ax.set_title("Where they sit: r–z density + field lines", fontsize=11)
cb = fig.colorbar(h[3], ax=ax, shrink=0.75, pad=0.02); cb.set_label("electrons per bin")
fig.suptitle("Electron confinement (WarpX, collisionless test electrons, 400 V / 1 mm sheath)\n" + CAPTION,
             x=0.01, ha="left", fontweight="bold", fontsize=13)
save(fig, "03_electron_confinement")

# ---------- 4. survival vs v2 ----------
fig, ax = plt.subplots(figsize=(9, 4.8))
t3, f3, n3 = survival(ENS); t2, f2, n2 = survival(V2)
ax.plot(t2[1:], 100 * f2[1:], color=GREY, lw=2, label=f"design v2 ({n2} electrons)")
ax.plot(t3[1:], 100 * f3[1:], color=ACC, lw=2.4, label=f"V3.1 final ({n3} electrons)")
for t, f, c in ((t3, f3, ACC), (t2, f2, GREY)):
    ax.text(t[-1] * 1.05, 100 * f[-1], f"{100*f[-1]:.1f}%", color=c, va="center", fontweight="bold")
ax.set(xscale="log", xlim=(1, 1600), ylim=(0, 105), xlabel="time [ns]", ylabel="electrons still trapped [%]")
ax.legend(loc="lower left"); ax.grid(alpha=0.25)
ax.set_title("V3.1 keeps 94% of electrons; v2 kept 2%", pad=24)
ax.text(0, 1.03, CAPTION + " · collisionless WarpX test", transform=ax.transAxes, fontsize=9, color="#6b7280")
save(fig, "04_survival_vs_v2")

# ---------- 5. ionization (MCC) ----------
man = json.load(open(f"{MCC}_manifest.json")); N = man["N_E"]
ms = sorted(glob.glob(f"{MCC}_output/snap/openpmd_*.h5"), key=lambda f: int(f.split("_")[-1][:-3]))
ions, _ = species(ms[-1], "ions")
scr, _ = species(glob.glob(f"{MCC}_output/losses/particles_at_zlo/*.h5")[0], "ions")
ix = np.concatenate([ions["x"], scr["x"]]) * 1e3; iy = np.concatenate([ions["y"], scr["y"]]) * 1e3
iz = np.concatenate([ions["z"], scr["z"]]) * 1e3
ir = np.hypot(ix, iy)
cnt = open(f"{MCC}_output/counts.txt").readline().strip("#\n").split()
col = {k.split("]")[1].split("(")[0]: i for i, k in enumerate(cnt)}
cd = np.loadtxt(f"{MCC}_output/counts.txt"); tc = cd[:, 1] * 1e9
created = cd[:, col["ions_macroparticles"]] + np.array([(scr["timeScraped"] * 1e9 <= tt).sum() for tt in tc])
tE, Em = [], []
for f in ms:
    d, t = species(f, "electrons")
    if d:
        tE.append(t * 1e9); Em.append(ekin_eV(d).mean())

fig = plt.figure(figsize=(14, 10))
gs = fig.add_gridspec(2, 2, hspace=0.32, wspace=0.25)
ax = fig.add_subplot(gs[0, 0]); ax.set_facecolor("black")
bx = np.arange(-56, 57, 1.0); H, _, _ = np.histogram2d(ix, iy, bins=[bx, bx])
g = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2); g /= g.sum()
H = np.apply_along_axis(lambda v: np.convolve(v, g, "same"), 0, H)
H = np.apply_along_axis(lambda v: np.convolve(v, g, "same"), 1, H)
im = ax.pcolormesh(bx, bx, np.ma.masked_less(H.T, 0.02), cmap="inferno", shading="flat", rasterized=True)
h = (None, None, None, im)
ax.add_patch(Circle((0, 0), R_TGT, fc="none", ec="#fbbf24", lw=1, ls="--"))
ax.set(xlim=(-56, 56), ylim=(-56, 56), aspect="equal", xlabel="x [mm]", ylabel="y [mm]")
ax.set_title(f"Ionization seen from above: {len(ix):,} ions".replace(",", " "), fontsize=11)
cb = fig.colorbar(h[3], ax=ax, shrink=0.85, pad=0.02); cb.set_label("ions per mm² (1.5 mm smoothing)")
ax = fig.add_subplot(gs[0, 1])
h = ax.hist2d(ir, iz, bins=[np.arange(0, 61, 1.0), np.arange(0, 31, 0.75)], cmap="inferno", cmin=1)
ax.contour(r, z, psi.T, levels=lv, colors="#9ca3af", linewidths=0.6, alpha=0.8, negative_linestyles="solid")
ax.set_facecolor("black")
ax.set(xlim=(0, 60), ylim=(0, 30), xlabel="r [mm]", ylabel="z above target [mm]")
ax.set_title("Ionization in the r–z plane, with field lines", fontsize=11)
cb = fig.colorbar(h[3], ax=ax, shrink=0.85, pad=0.02); cb.set_label("ions per bin")
ax = fig.add_subplot(gs[1, 0])
e = np.arange(0, 62, 2.0); near = iz < 10
hh, _ = np.histogram(ir[near], bins=e); dens = hh / (np.pi * (e[1:]**2 - e[:-1]**2))
ax.bar(e[:-1] + 1, dens, width=1.8, color=[ACC if v == dens.max() else "#93c5fd" for v in dens])
ax.axvline(R_RACE, color=DARK, ls=":", lw=1); ax.axvline(R_TGT, color=COPPER, ls="--", lw=1)
ax.text(R_RACE + 1, dens.max() * 1.02, "racetrack", fontsize=9); ax.text(R_TGT + 1, dens.max() * 0.6, "target\nedge", fontsize=9, color=COPPER)
cs = np.cumsum(hh) / hh.sum(); lo, hi = e[np.searchsorted(cs, 0.05)], e[np.searchsorted(cs, 0.95) + 1]
ax.annotate("", (lo, dens.max() * 1.1), (hi, dens.max() * 1.1), arrowprops=dict(arrowstyle="<->", color=DARK))
ax.text((lo + hi) / 2, dens.max() * 1.14, f"90% of ionization: r = {lo:.0f}–{hi:.0f} mm", ha="center", fontsize=9.5)
ax.set(xlim=(0, 60), ylim=(0, dens.max() * 1.25), xlabel="r [mm]", ylabel="ionizations per mm² (z < 10 mm)")
ax.set_title("Expected erosion profile", fontsize=11); ax.grid(axis="y", alpha=0.25)
ax = fig.add_subplot(gs[1, 1])
ax.plot(tc, created / N, color=ACC, lw=2.4)
ax.set(xlabel="time [ns]", ylabel="ionizations per primary electron", ylim=(0, 15))
ax.text(tc[-1], created[-1] / N + 0.5, f"{created[-1]/N:.1f}", color=ACC, ha="right", fontweight="bold", fontsize=12)
a2 = ax.twinx(); a2.spines["right"].set_visible(True)
a2.plot(tE, Em, color=GREY, lw=1.8); a2.set_yscale("log"); a2.set_ylabel("mean electron energy [eV]", color="#6b7280")
a2.axhline(15.76, color=GREY, ls=":", lw=1); a2.text(tc[-1], 17.5, "Ar ionization threshold 15.8 eV", ha="right", fontsize=8.5, color="#6b7280")
ax.set_title(f"Ionization per electron and cooling ({400/(created[-1]/N):.0f} eV per ion pair)", fontsize=11)
ax.grid(alpha=0.25)
fig.suptitle("Ionization with electron–argon collisions (WarpX MCC, Ar 0.5 Pa, 200 primaries, 800 ns)",
             x=0.06, ha="left", fontweight="bold", fontsize=13, y=0.97)
fig.text(0.06, 0.935, CAPTION, fontsize=9, color="#6b7280")
save(fig, "05_ionization_mcc")

# ---------- 6. optimization ----------
fig, axs = plt.subplots(1, 2, figsize=(14, 5))
c2s = [-1300, -1400, -1450, -1500, -1550, -1600, -1700]
tot, edg, err = [], [], []
for c in c2s:
    tg = f"ensemble_500g_2000e_v31_c2m{-c}"; _, f, n = survival(tg)
    tot.append(100 * f[-1]); err.append(100 * np.sqrt(f[-1] * (1 - f[-1]) / n)); edg.append(100 * band(tg, 48, 52))
ax = axs[0]
ax.plot(c2s, edg, "o--", color=GREY, lw=1.5, label="electrons launched at the target edge (48–52 mm)")
ax.errorbar(c2s, tot, yerr=err, fmt="o-", color=ACC, lw=2.2, capsize=3, label="all electrons")
ax.axvline(-1450, color=ACC, alpha=0.25, lw=10)
ax.text(-1450, 102.5, "chosen −1450 At", ha="center", color=ACC, fontsize=9.5, fontweight="bold")
ax.set(xlabel="C2 [At]  (C1 = +3000 At)", ylabel="trapped after 1200 ns [%]", ylim=(45, 106))
ax.invert_xaxis(); ax.legend(loc="lower left", bbox_to_anchor=(0, 0.02)); ax.grid(alpha=0.25)
ax.set_title("C2: strongest setting before the target edge opens", fontsize=11)
cs1 = np.genfromtxt("v31_c1_sweep_summary.csv", delimiter=",", names=True)
ax = axs[1]
ax.plot(cs1["P_total_W"], 100 * cs1["surv_end"], "-", color=GREY, lw=1.5)
for row in cs1:
    sel = int(row["C1_At"]) == 3000
    ax.errorbar(row["P_total_W"], 100 * row["surv_end"], yerr=100 * row["err_end"], fmt="o",
                color=ACC if sel else GREY, ms=9 if sel else 6, capsize=3)
    ax.text(row["P_total_W"] + 4, 100 * row["surv_end"] - 1.8, f"{int(row['C1_At'])} At",
            fontsize=9, color=ACC if sel else "#4b5563", fontweight="bold" if sel else "normal")
ax.set(xlabel="coil heat C1 + C2 at 80 °C [W]", ylabel="trapped after 1200 ns [%]", xlim=(0, 215), ylim=(65, 100))
ax.grid(alpha=0.25)
ax.set_title("C1 (C2 = −0.483 × C1): trapping levels off at 3000 At", fontsize=11)
fig.suptitle("Choosing the coil currents (2000 electrons per point, ±1σ)", x=0.06, ha="left", fontweight="bold", fontsize=13, y=1.03)
save(fig, "06_optimization")
print("done")
