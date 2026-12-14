"""
Magnetron V3.1 - electron confinement ensemble (test-particle, solver off).
Derived from ensemble_confinement.py (Magnetron 2.0). Changes for V3.1:
  - field: FEMM axisymmetric model of the V3.1 Fusion section, converted to 3D
    (magnetron_v31_B3d.h5, z = 0 at the target face), C1 +3000 At / C2 -1800 At
  - target face = domain z-low at z = 0; flat target r <= 50 mm, nothing of the
    magnetron protrudes above the target face -> no embedded boundary
  - emission band 2..50 mm, box +-75 mm x 90 mm
  - same 400 V / 1 mm sheath and same time base (2.4 ns "gyro") as the v1/v2 runs

Electrons are emitted from the target face (z = 0) like secondary electrons,
accelerated through a 400 V / 1 mm model sheath, then followed in the Ansys B field
for N_GYRO gyro-periods. Every surface absorbs: target face, inner pole, bevelled
outer rim (embedded boundary) and the box walls.

Usage (from the folder containing magnetron_2_0_EB_400V_fixed.h5):
    python -u ensemble_confinement.py 50 300 2>&1 | tee ensemble_50g.log     # short check
    python -u ensemble_confinement.py 500 500 2>&1 | tee ensemble_500g.log   # decisive run
Arguments: N_GYRO  N_ELECTRONS   (defaults 500 500)

One "gyro" here = 2.4 ns: the gyroperiod of a 400 eV electron in the ~15 mT
field over the racetrack. Local gyroperiods vary with |B|.
"""
import sys, time, json, argparse
import numpy as np
from pywarpx import picmi
import pywarpx

ap = argparse.ArgumentParser()
ap.add_argument("n_gyro", type=int, nargs="?", default=500)
ap.add_argument("n_e", type=int, nargs="?", default=500)
ap.add_argument("--field", default="magnetron_v31_B3d.h5",
                help="openPMD file to load B from")
ap.add_argument("--suffix", default="", help="added to the run tag, e.g. _axisym")
ap.add_argument("--half-width", type=float, default=0.075,
                help="x/y half-width of the box [m]; must lie inside the field file (+-77 mm)")
ap.add_argument("--shield", action="store_true",
                help="add the grounded shield ring + PEEK lip (REACTOR_ATACHMENT_ASSEMBLY_v3) as an absorbing embedded boundary")
ap.add_argument("--shield-r", type=float, default=0.060, help="shield inner radius [m] (v3: 60 mm)")
ap.add_argument("--shield-z0", type=float, default=0.004, help="shield underside above the target face [m] (v3: 4.0 mm)")
ap.add_argument("--shield-z1", type=float, default=0.011, help="top of ring + PEEK lip above the target face [m] (v3: 11.0 mm)")
args = ap.parse_args()
N_GYRO, N_E = args.n_gyro, args.n_e
SEED = 20261120
T_GYRO_REF = 2.4e-9
DT = 5.0e-12
MAX_STEPS = int(round(N_GYRO * T_GYRO_REF / DT))
TAG = f"ensemble_{N_GYRO}g_{N_E}e_v31{args.suffix}"
OUT = f"{TAG}_output"

# ---------------- geometry (from vacuum_mask of the field file) ----------------
Z_TARGET = 0.0
Z_TOP = 0.090
R_EMIT_MIN, R_EMIT_MAX = 0.002, 0.050      # emission band on the target face (target r <= 50 mm)

# ---------------- sheath model ----------------
V_CATHODE, D_SHEATH = 400.0, 1.0e-3
E0 = 2.0 * V_CATHODE / D_SHEATH             # linear-field sheath, integral = V_CATHODE

# ---------------- secondary-electron launch distribution ----------------
e, m_e, c = 1.602176634e-19, 9.1093837139e-31, 299792458.0
rng = np.random.default_rng(SEED)
r0 = np.sqrt(rng.uniform(R_EMIT_MIN**2, R_EMIT_MAX**2, N_E))   # uniform per unit area
phi0 = rng.uniform(0, 2 * np.pi, N_E)
E_eV = np.clip(rng.gamma(2.0, 1.5, N_E), 0.2, 20.0)             # mean ~3 eV
cos_t = np.sqrt(rng.uniform(0, 1, N_E))                         # cosine (Lambert) emission
sin_t = np.sqrt(1 - cos_t**2)
psi = rng.uniform(0, 2 * np.pi, N_E)
v = np.sqrt(2 * E_eV * e / m_e)
gam = 1 / np.sqrt(1 - (v / c) ** 2)
ux, uy, uz = gam * v * sin_t * np.cos(psi), gam * v * sin_t * np.sin(psi), gam * v * cos_t
x0, y0 = r0 * np.cos(phi0), r0 * np.sin(phi0)
z0 = np.full(N_E, Z_TARGET + 10e-6)

HW = args.half_width
NXY = int(round(2 * HW / 0.0009375 / 16)) * 16    # ~0.94 mm cells, 2 boxes per axis
grid = picmi.Cartesian3DGrid(
    number_of_cells=[NXY, NXY, int(round((Z_TOP - Z_TARGET) / 0.0009375))],
    lower_bound=[-HW, -HW, Z_TARGET],
    upper_bound=[HW, HW, Z_TOP],
    lower_boundary_conditions=["dirichlet"] * 3,
    upper_boundary_conditions=["dirichlet"] * 3,
    lower_boundary_conditions_particles=["absorbing"] * 3,
    upper_boundary_conditions_particles=["absorbing"] * 3,
    warpx_max_grid_size=NXY // 2,           # 8 boxes (fewer boxes = less GPU overhead)
)
solver = picmi.ElectromagneticSolver(grid=grid, method="Yee", cfl=0.5)  # switched off below

# Shield (v3 assembly): stainless ring lip r >= 60 mm, z 4.0-8.5 mm, with the PEEK lip on top up to 11.0 mm.
# Treated as one absorbing solid (implicit function > 0 inside). The ring's vertical wall (r 87.5 mm) lies outside the box.
EB_KW, EB_SCRAPE = {}, {}
if args.shield:
    _r = "sqrt(x*x+y*y)"
    _eb = f"min({_r}-{args.shield_r}, min(z-{args.shield_z0}, {args.shield_z1}-z))"
    EB_KW = dict(warpx_embedded_boundary=picmi.EmbeddedBoundary(implicit_function=_eb))
    EB_SCRAPE = dict(warpx_save_particles_at_eb=1)

# V3.1: no embedded boundary (flat target, nothing above the target face)

dist = picmi.ParticleListDistribution(
    x=list(x0), y=list(y0), z=list(z0),
    ux=list(ux), uy=list(uy), uz=list(uz), weight=[1.0] * N_E)

# Record where electrons are absorbed, if this PICMI build supports it.
# Only pole/rim surfaces and the target face are recorded: recording all six box
# walls cost ~60% of run time in the 50-gyro check. Box-wall losses = the remainder.
scrape_kw = dict(warpx_save_particles_at_zlo=1, **EB_SCRAPE)
try:
    electrons = picmi.Species(particle_type="electron", name="electrons",
                              initial_distribution=dist, warpx_do_not_deposit=True, **scrape_kw)
    SCRAPE = hasattr(picmi, "ParticleBoundaryScrapingDiagnostic")
except Exception as exc:
    print("Loss-position recording not available in this build:", exc)
    electrons = picmi.Species(particle_type="electron", name="electrons",
                              initial_distribution=dist, warpx_do_not_deposit=True)
    SCRAPE = False

sim = picmi.Simulation(solver=solver, time_step_size=DT, max_steps=MAX_STEPS, verbose=1,
                       warpx_used_inputs_file=f"{TAG}_used_inputs", **EB_KW)
sim.add_species(electrons, layout=picmi.PseudoRandomLayout(n_macroparticles=N_E),
                initialize_self_field=False)

sim.add_applied_field(picmi.LoadAppliedField(
    read_fields_from_path=args.field, load_E=False, load_B=True))
sim.add_applied_field(picmi.AnalyticAppliedField(
    Ex_expression="0.0", Ey_expression="0.0",
    Ez_expression=f"if(z-{Z_TARGET}<{D_SHEATH}, -{E0}*(1-(z-{Z_TARGET})/{D_SHEATH}), 0.0)"))

# Snapshots of all live electrons every 5 ns; survivor count every 0.5 ns.
sim.add_diagnostic(picmi.ParticleDiagnostic(
    name="snap", period=1000, species=[electrons], data_list=["position", "momentum"],
    write_dir=OUT, warpx_format="openpmd", warpx_openpmd_backend="h5"))
sim.add_diagnostic(picmi.ReducedDiagnostic(
    diag_type="ParticleNumber", name="survivors", period=100, path=f"{OUT}/"))
if SCRAPE:
    sim.add_diagnostic(picmi.ParticleBoundaryScrapingDiagnostic(
        name="losses", period=MAX_STEPS, species=[electrons],
        data_list=["position", "momentum"], write_dir=OUT,
        warpx_format="openpmd", warpx_openpmd_backend="h5"))

# Save launch conditions (row order = WarpX id order) for the analysis.
np.savez(f"{TAG}_launch.npz", x0=x0, y0=y0, z0=z0, r0=r0, phi0=phi0, E0_eV=E_eV,
         cos_theta=cos_t, ux=ux, uy=uy, uz=uz)
json.dump(dict(N_GYRO=N_GYRO, N_E=N_E, SEED=SEED, DT=DT, MAX_STEPS=MAX_STEPS,
               T_GYRO_REF=T_GYRO_REF, V_CATHODE=V_CATHODE, D_SHEATH=D_SHEATH,
               field_file=args.field, B_only=True, half_width_m=HW, geometry="v31", z_top_m=Z_TOP, shield=bool(args.shield), shield_r=args.shield_r, shield_z=[args.shield_z0, args.shield_z1],
               emission_band_m=[R_EMIT_MIN, R_EMIT_MAX], loss_recording=SCRAPE),
          open(f"{TAG}_manifest.json", "w"), indent=2)

sim.initialize_inputs()
pywarpx.algo.maxwell_solver = "none"
# Reserve 4 GiB of GPU memory instead of AMReX's default 3/4 of the card
# (field file ~0.44 GB + 200-500 test electrons; leaves room for the desktop/other apps)
pywarpx.amrex.the_arena_init_size = 4 * 1024**3
print(f"{TAG}: {N_E} electrons, {MAX_STEPS} steps ({MAX_STEPS*DT*1e9:.1f} ns), "
      f"solver = {pywarpx.algo.maxwell_solver}, loss recording = {SCRAPE}")
t0 = time.time()
sim.step(MAX_STEPS)
wall = time.time() - t0
print(f"{TAG} DONE: {MAX_STEPS} steps in {wall/60:.1f} min ({1e3*wall/MAX_STEPS:.2f} ms/step)")
