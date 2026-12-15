"""Side-view plasma figures from the self-consistent RZ run, styled like make_figures_v31.py.
Usage: python3 make_plasma_figures.py [field_dump.h5]   (default: latest dump) -> figures_v31/1x_*.png/.pdf"""
import os, sys, glob, numpy as np, h5py, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.patches import Rectangle
OUT = "figures_v31"; os.makedirs(OUT, exist_ok=True)
RUN = "rzpic_10us_v31_c2m1450_shield_output/"
E_CH = 1.602176634e-19
STEEL, COPPER, COIL, DARK = "#7b8794", "#c27c3e", "#d9a066", "#1f2937"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.edgecolor": "#4b5563", "axes.spines.top": False, "axes.spines.right": False,
    "savefig.dpi": 220, "savefig.bbox": "tight"})
CAPTION = "Magnetron V3.1 · C1 = +3000 At, C2 = −1450 At · Ar 0.5 Pa · 600 V / 8 kΩ · self-consistent RZ PIC-MCC"
def save(fig, name):
    fig.savefig(f"{OUT}/{name}.png"); fig.savefig(f"{OUT}/{name}.pdf"); plt.close(fig); print("saved", name)

def hardware(ax, labels=True):
    parts = [(3,16,-48,-8,STEEL,"pole"),(40,50,-48,-8,STEEL,None),(16,40,-48,-38,STEEL,None),
             (17,39,-37,-9,COIL,"C1"),(55,70,-46,-14,COIL,"C2"),(0,60,-8,-3,"#d6b48a",None),(0,50,-3,0,COPPER,None),
             (60,80,4,11,"#6b7280","shield")]   # grounded shield as modelled: r>=60 mm, z 4-11 mm
    for r0,r1,z0,z1,c,lab in parts:
        for s in (1,-1):
            ax.add_patch(Rectangle((r0 if s>0 else -r1, z0), r1-r0, z1-z0, fc=c, ec="#374151", lw=0.6, zorder=3))
        if labels and lab and lab!="shield":
            ax.text((r0+r1)/2,(z0+z1)/2,lab,ha="center",va="center",fontsize=9,fontweight="bold",zorder=4,
                    color="white" if c==STEEL else DARK)
    if labels:
        ax.text(25,-1.6,"Cu target",ha="center",va="center",fontsize=7.5,color="white",zorder=4)
        ax.text(70,12,"shield",ha="center",va="bottom",fontsize=8,color="white",zorder=4)
    ax.add_patch(Rectangle((-3,-48),6,40,fc="#dbeafe",ec="none",zorder=3))

# magnetic field lines (flux function) from FEMM grid
d = np.loadtxt("magnetron_v31_c2m1450_grid.fld", comments="%")
fr, fz = np.unique(d[:,0]), np.unique(d[:,2]); Bz = d[:,5].reshape(len(fr), len(fz))
f = Bz*fr[:,None]
psi = np.vstack([np.zeros((1,len(fz))), np.cumsum(0.5*(f[1:]+f[:-1])*np.diff(fr)[:,None], axis=0)])
frm = np.concatenate([-fr[:0:-1], fr]); psim = np.vstack([psi[:0:-1], psi])

def load(fn):
    h = h5py.File(fn); it = list(h["data"].keys())[0]; m = h[f"data/{it}/fields"]
    t = h[f"data/{it}"].attrs["time"]*1e6
    phi = m["phi"][0]; ne = -m["rho_electrons"][0]/E_CH; ni = m["rho_ions"][0]/E_CH
    dz, dr = m["phi"].attrs["gridSpacing"]; nz, nr = phi.shape
    zc = (np.arange(nz)+0.5)*dz*1e3; rc = (np.arange(nr)+0.5)*dr*1e3
    return t, rc, zc, phi, ne, ni
mir = lambda a: np.hstack([a[:, ::-1], a])          # (z, r) -> (z, -r..r)

def frame(ax, t, title):
    lv = np.linspace(psim.min(), psim.max(), 34)[1:-1]
    ax.contour(frm, fz, psim.T, levels=lv, colors="white", linewidths=0.5, alpha=0.45, negative_linestyles="solid")
    hardware(ax)
    ax.set(xlim=(-80,80), ylim=(-50,60), aspect="equal", xlabel="r [mm]", ylabel="z above target face [mm]")
    ax.set_title(title, pad=26)
    ax.text(0, 1.015, CAPTION + f" · t = {t:.2f} µs", transform=ax.transAxes, fontsize=8.5, color="#6b7280")

files = sorted(glob.glob(RUN+"fields/openpmd_*.h5"))
fn = sys.argv[1] if len(sys.argv) > 1 else files[-1]
t, rc, zc, phi, ne, ni = load(fn); rcm = np.concatenate([-rc[::-1], rc])

# 13: electron density side view
fig, ax = plt.subplots(figsize=(10, 7.4))
pc = ax.pcolormesh(rcm, zc, np.clip(mir(ne), 1e13, None), norm=LogNorm(1e14, 2e16), cmap="inferno", shading="auto", rasterized=True)
frame(ax, t, "Plasma (electron density) above the target")
iz, ir = np.unravel_index(np.argmax(ne), ne.shape)
ax.annotate(f"peak {ne.max():.1e} m⁻³\nr = {rc[ir]:.1f} mm, z = {zc[iz]:.1f} mm", (rc[ir], zc[iz]), (20, 35), color="white", fontsize=9,
            arrowprops=dict(arrowstyle="-", color="white", lw=0.8), zorder=6)
cb = fig.colorbar(pc, ax=ax, shrink=0.7, pad=0.02); cb.set_label("n$_e$ [m$^{-3}$]")
save(fig, "13_plasma_density_sideview")

# 14: potential side view
fig, ax = plt.subplots(figsize=(10, 7.4))
pc = ax.pcolormesh(rcm, zc, mir(phi), cmap="viridis", shading="auto", rasterized=True)
ax.contour(rcm, zc, mir(phi), levels=np.arange(-300, 1, 25), colors="k", linewidths=0.4, alpha=0.5)
frame(ax, t, "Electric potential (cathode sheath and presheath)")
cb = fig.colorbar(pc, ax=ax, shrink=0.7, pad=0.02); cb.set_label("φ [V]")
save(fig, "14_potential_sideview")

# 15: ignition sequence (density, small multiples)
want = [0.5, 1.0, 2.0, 4.0, 7.0, 10.0]
tt_all = [load(x)[0] for x in files]
sel = [files[min(range(len(files)), key=lambda k: abs(tt_all[k]-w))] for w in want]
fig, axs = plt.subplots(2, 3, figsize=(13, 4.6), constrained_layout=True)
for ax, x in zip(axs.flat, sel[:6]):
    tt, rr, zz, _, nn, _ = load(x)
    pc = ax.pcolormesh(np.concatenate([-rr[::-1], rr]), zz, np.clip(mir(nn),1e13,None), norm=LogNorm(1e14,2e16), cmap="inferno", shading="auto", rasterized=True)
    hardware(ax, labels=False)
    ax.set(xlim=(-80,80), ylim=(-12,60), aspect="equal"); ax.set_title(f"t = {tt:.1f} µs", fontsize=11)
    ax.tick_params(labelsize=8)
fig.colorbar(pc, ax=axs, shrink=0.8, label="n$_e$ [m$^{-3}$]")
fig.suptitle("Discharge ignition: electron density, side view (r and z in mm)", x=0.02, ha="left", fontweight="bold")
save(fig, "15_plasma_ignition_sequence")

# ---------- top views (axisymmetric run -> profiles revolved around the axis) ----------
from matplotlib.patches import Circle
def topframe(ax, title):
    ax.add_patch(Circle((0,0), 50, fill=False, ec="#c27c3e", lw=1.4, zorder=4))
    ax.add_patch(Circle((0,0), 60, fill=False, ec="#9ca3af", lw=1.2, ls="--", zorder=4))
    ax.add_patch(Circle((0,0), 30.87, fill=False, ec="#67e8f9", lw=0.9, ls=":", zorder=4))
    ax.text(0, -47, "target edge Ø100", color="#c27c3e", ha="center", fontsize=8, zorder=5)
    ax.text(0, -57.5, "shield r = 60", color="#9ca3af", ha="center", fontsize=8, zorder=5)
    ax.text(0, 33, "racetrack r = 30.9", color="#67e8f9", ha="center", fontsize=8, zorder=5)
    ax.set(xlim=(-70,70), ylim=(-70,70), aspect="equal", xlabel="x [mm]", ylabel="y [mm]")
    ax.set_title(title, pad=26)
X, Y = np.meshgrid(np.linspace(-70,70,561), np.linspace(-70,70,561)); RR = np.hypot(X, Y)

# 16: plasma seen from above, averaged over 0-5 mm above the target
t, rc, zc, phi, ne, ni = load(fn)
prof = ne[zc < 5].mean(axis=0)
img = np.interp(RR, rc, prof, right=np.nan)
fig, ax = plt.subplots(figsize=(7.6, 7.0)); ax.set_facecolor("black")
pc = ax.pcolormesh(X, Y, np.clip(img,1e13,None), norm=LogNorm(1e14, 2e16), cmap="inferno", shading="auto", rasterized=True)
topframe(ax, "Plasma seen from above (0–5 mm over the target)")
ax.text(0, 1.015, f"electron density, average over z = 0–5 mm · t = {t:.2f} µs · axisymmetric RZ run", transform=ax.transAxes, fontsize=8.5, color="#6b7280")
cb = fig.colorbar(pc, ax=ax, shrink=0.8, pad=0.02); cb.set_label("n$_e$ [m$^{-3}$]")
save(fig, "16_plasma_topview")

# 17: ion bombardment of the target face = where it will erode
z_ = np.load(RUN+"erosion.npz"); re_ = z_["r_edges_m"]*1e3; rm_ = 0.5*(re_[1:]+re_[:-1])
area = np.pi*(re_[1:]**2-re_[:-1]**2)*1e-6
flux_ = z_["ions"]/area
tt = np.loadtxt(RUN+"circuit.csv", delimiter=",", skiprows=1)[:,1].max()
img = np.where(RR <= 50, np.interp(RR, rm_, flux_), np.nan)
fig, ax = plt.subplots(figsize=(7.6, 7.0))
pc = ax.pcolormesh(X, Y, img, cmap="magma", shading="auto", rasterized=True)
topframe(ax, "Ion bombardment of the target (erosion pattern)")
ax.text(0, 1.015, f"Ar⁺ hits per m² summed over t = 0–{tt:.2f} µs · self-consistent RZ run", transform=ax.transAxes, fontsize=8.5, color="#6b7280")
cb = fig.colorbar(pc, ax=ax, shrink=0.8, pad=0.02); cb.set_label("ions per m²")
save(fig, "17_erosion_topview")

# 18: discharge ignition - cathode voltage and current vs time
c = np.genfromtxt(RUN+"circuit.csv", delimiter=",", names=True)
fig, ax = plt.subplots(figsize=(9, 4.8))
ax.plot(c["t_us"], c["V_target"], color="#2563eb", lw=2, label="cathode voltage")
ax.axhline(600, color="#9ca3af", ls=":", lw=1); ax.text(0.1, 585, "supply 600 V", color="#6b7280", fontsize=8.5, va="top")
ax.set(xlabel="time [µs]", ylabel="cathode voltage [V]", ylim=(0, 650), xlim=(0, c["t_us"].max()))
ax2 = ax.twinx(); ax2.spines["right"].set_visible(True)
ax2.plot(c["t_us"], c["I_filt_mA"], color="#ea580c", lw=2, label="discharge current (200 ns filter)")
ax2.set(ylabel="current [mA]", ylim=(0, 65))
ax.set_title("Discharge ignition and approach to the operating point", pad=26)
ax.text(0, 1.03, CAPTION, transform=ax.transAxes, fontsize=8.5, color="#6b7280")
ax.text(c["t_us"][-1], c["V_target"][-1]+12, f"{c['V_target'][-1]:.0f} V", color="#2563eb", ha="right", fontsize=9.5, fontweight="bold")
ax2.text(c["t_us"][-1], c["I_filt_mA"][-1]+2.5, f"{c['I_filt_mA'][-1]:.1f} mA", color="#ea580c", ha="right", fontsize=9.5, fontweight="bold")
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1+h2, l1+l2, loc="center right", frameon=False, fontsize=9)
save(fig, "18_discharge_ignition")
