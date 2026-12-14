"""
Magnetron V3.1 - secondary electrons WITH electron-argon collisions (Monte Carlo collisions).

Same setup as ensemble_confinement_v31.py (field solver off, B from the FEMM V3.1 field,
400 V / 1 mm linear sheath, secondary electrons from the target face, absorbing walls),
plus a uniform argon background at --pressure / --tgas with
  - elastic scattering        (Zatsarinny & Bartschat 2004)
  - excitation, 11.5 eV        (Yamabe, Buckman & Phelps 1983)
  - ionization, 15.76 eV       (Biagi, MagBoltz 8.97)
from warpx-data/MCC_cross_sections/Ar. Every ionization adds a new (cold) electron to
"electrons" and an Ar+ ion to "ions"; both are test particles (no space charge).

Figures of merit: ionizations per primary electron, where ionization happens,
where the ions hit the target.

Usage (from the folder with the field file):
    python -u ensemble_mcc_v31.py 200 200 --field magnetron_v31_B3d_c2m1450.h5 --suffix _c2m1450   # check
    python -u ensemble_mcc_v31.py 1000 3000 --field magnetron_v31_B3d_c2m1450.h5 --suffix _c2m1450 # full
Arguments: N_PRIMARY  T_END_ns
"""
import os, sys, time, json, argparse
import numpy as np
from pywarpx import picmi
import pywarpx

ap = argparse.ArgumentParser()
ap.add_argument("n_e", type=int, nargs="?", default=200, help="primary (secondary-emission) electrons")
ap.add_argument("t_end_ns", type=float, nargs="?", default=200.0, help="simulated time [ns]")
ap.add_argument("--field", default="magnetron_v31_B3d_c2m1450.h5")
ap.add_argument("--suffix", default="")
ap.add_argument("--pressure", type=float, default=0.5, help="argon pressure [Pa]")
ap.add_argument("--tgas", type=float, default=300.0, help="gas temperature [K]")
ap.add_argument("--xs", default="../warpx-data/MCC_cross_sections/Ar", help="cross-section folder")
ap.add_argument("--half-width", type=float, default=0.075)
ap.add_argument("--snap-ns", type=float, default=20.0, help="snapshot interval [ns]")
ap.add_argument("--shield", action="store_true",
                help="add the grounded shield ring + PEEK lip (REACTOR_ATACHMENT_ASSEMBLY_v3) as an absorbing embedded boundary")
ap.add_argument("--shield-r", type=float, default=0.060, help="shield inner radius [m] (v3: 60 mm)")
ap.add_argument("--shield-z0", type=float, default=0.004, help="shield underside above the target face [m] (v3: 4.0 mm)")
ap.add_argument("--shield-z1", type=float, default=0.011, help="top of ring + PEEK lip above the target face [m] (v3: 11.0 mm)")
args = ap.parse_args()

for f in ("electron_scattering.dat", "excitation_1.dat", "ionization.dat"):
    if not os.path.isfile(os.path.join(args.xs, f)):
        sys.exit(f"cross-section file missing: {os.path.join(args.xs, f)}")
if not os.path.isfile(args.field):
    sys.exit(f"field file missing: {args.field}")

N_E = args.n_e
SEED = 20261201
DT = 5.0e-12
MAX_STEPS = int(round(args.t_end_ns * 1e-9 / DT))
SNAP = max(1, int(round(args.snap_ns * 1e-9 / DT)))
TAG = f"mcc_{int(args.t_end_ns)}ns_{N_E}e_v31{args.suffix}"
OUT = f"{TAG}_output"

Z_TARGET, Z_TOP = 0.0, 0.090
R_EMIT_MIN, R_EMIT_MAX = 0.002, 0.050
V_CATHODE, D_SHEATH = 400.0, 1.0e-3
E0 = 2.0 * V_CATHODE / D_SHEATH

e, m_e, c, kB, amu = 1.602176634e-19, 9.1093837139e-31, 299792458.0, 1.380649e-23, 1.66053906660e-27
M_AR = 39.948 * amu
N_GAS = args.pressure / (kB * args.tgas)

# same secondary-electron launch distribution as the confinement runs
rng = np.random.default_rng(SEED)
r0 = np.sqrt(rng.uniform(R_EMIT_MIN**2, R_EMIT_MAX**2, N_E))
phi0 = rng.uniform(0, 2 * np.pi, N_E)
E_eV = np.clip(rng.gamma(2.0, 1.5, N_E), 0.2, 20.0)
cos_t = np.sqrt(rng.uniform(0, 1, N_E)); sin_t = np.sqrt(1 - cos_t**2)
psi = rng.uniform(0, 2 * np.pi, N_E)
v = np.sqrt(2 * E_eV * e / m_e); gam = 1 / np.sqrt(1 - (v / c) ** 2)
ux, uy, uz = gam * v * sin_t * np.cos(psi), gam * v * sin_t * np.sin(psi), gam * v * cos_t
x0, y0 = r0 * np.cos(phi0), r0 * np.sin(phi0)
z0 = np.full(N_E, Z_TARGET + 10e-6)

HW = args.half_width
NXY = int(round(2 * HW / 0.0009375 / 16)) * 16
grid = picmi.Cartesian3DGrid(
    number_of_cells=[NXY, NXY, int(round((Z_TOP - Z_TARGET) / 0.0009375))],
    lower_bound=[-HW, -HW, Z_TARGET], upper_bound=[HW, HW, Z_TOP],
    lower_boundary_conditions=["dirichlet"] * 3, upper_boundary_conditions=["dirichlet"] * 3,
    lower_boundary_conditions_particles=["absorbing"] * 3,
    upper_boundary_conditions_particles=["absorbing"] * 3,
    warpx_max_grid_size=NXY // 2)
solver = picmi.ElectromagneticSolver(grid=grid, method="Yee", cfl=0.5)   # switched off below

# Shield (v3 assembly): stainless ring lip r >= 60 mm, z 4.0-8.5 mm, with the PEEK lip on top up to 11.0 mm.
# Treated as one absorbing solid (implicit function > 0 inside). The ring's vertical wall (r 87.5 mm) lies outside the box.
EB_KW, EB_SCRAPE = {}, {}
if args.shield:
    _r = "sqrt(x*x+y*y)"
    _eb = f"min({_r}-{args.shield_r}, min(z-{args.shield_z0}, {args.shield_z1}-z))"
    EB_KW = dict(warpx_embedded_boundary=picmi.EmbeddedBoundary(implicit_function=_eb))
    EB_SCRAPE = dict(warpx_save_particles_at_eb=1)

dist = picmi.ParticleListDistribution(x=list(x0), y=list(y0), z=list(z0),
                                      ux=list(ux), uy=list(uy), uz=list(uz), weight=[1.0] * N_E)
electrons = picmi.Species(particle_type="electron", name="electrons", initial_distribution=dist,
                          warpx_do_not_deposit=True, warpx_save_particles_at_zlo=1, **EB_SCRAPE)
walls = {f"warpx_save_particles_at_{w}": 1 for w in ("xlo", "xhi", "ylo", "yhi", "zlo", "zhi")}
ions = picmi.Species(name="ions", charge=e, mass=M_AR, warpx_do_not_deposit=True, **walls, **EB_SCRAPE)

mcc = picmi.MCCCollisions(
    name="e_ar", species=electrons, background_density=N_GAS,
    background_temperature=args.tgas, background_mass=M_AR,
    scattering_processes={
        "elastic": {"cross_section": f"{args.xs}/electron_scattering.dat"},
        "excitation1": {"cross_section": f"{args.xs}/excitation_1.dat", "energy": 11.5},
        "ionization": {"cross_section": f"{args.xs}/ionization.dat", "energy": 15.7596112,
                       "species": ions},
    })

sim = picmi.Simulation(solver=solver, time_step_size=DT, max_steps=MAX_STEPS, verbose=1,
                       warpx_collisions=[mcc], warpx_used_inputs_file=f"{TAG}_used_inputs", **EB_KW)
sim.add_species(electrons, layout=picmi.PseudoRandomLayout(n_macroparticles=N_E),
                initialize_self_field=False)
sim.add_species(ions, layout=None, initialize_self_field=False)

sim.add_applied_field(picmi.LoadAppliedField(read_fields_from_path=args.field, load_E=False, load_B=True))
sim.add_applied_field(picmi.AnalyticAppliedField(
    Ex_expression="0.0", Ey_expression="0.0",
    Ez_expression=f"if(z-{Z_TARGET}<{D_SHEATH}, -{E0}*(1-(z-{Z_TARGET})/{D_SHEATH}), 0.0)"))

sim.add_diagnostic(picmi.ParticleDiagnostic(
    name="snap", period=SNAP, species=[electrons, ions], data_list=["position", "momentum"],
    write_dir=OUT, warpx_format="openpmd", warpx_openpmd_backend="h5"))
sim.add_diagnostic(picmi.ReducedDiagnostic(
    diag_type="ParticleNumber", name="counts", period=100, path=f"{OUT}/"))
sim.add_diagnostic(picmi.ParticleBoundaryScrapingDiagnostic(
    name="losses", period=MAX_STEPS, species=[electrons, ions], data_list=["position", "momentum"],
    write_dir=OUT, warpx_format="openpmd", warpx_openpmd_backend="h5"))

np.savez(f"{TAG}_launch.npz", x0=x0, y0=y0, z0=z0, r0=r0, phi0=phi0, E0_eV=E_eV,
         cos_theta=cos_t, ux=ux, uy=uy, uz=uz)
json.dump(dict(N_E=N_E, T_END_NS=args.t_end_ns, SEED=SEED, DT=DT, MAX_STEPS=MAX_STEPS, SNAP=SNAP,
               pressure_Pa=args.pressure, T_gas_K=args.tgas, n_gas_m3=N_GAS, cross_sections=args.xs,
               processes=["elastic", "excitation 11.5 eV", "ionization 15.76 eV"],
               V_CATHODE=V_CATHODE, D_SHEATH=D_SHEATH, field_file=args.field,
               half_width_m=HW, z_top_m=Z_TOP, shield=bool(args.shield), shield_r=args.shield_r, shield_z=[args.shield_z0, args.shield_z1], emission_band_m=[R_EMIT_MIN, R_EMIT_MAX]),
          open(f"{TAG}_manifest.json", "w"), indent=2)

sim.initialize_inputs()
pywarpx.algo.maxwell_solver = "none"
pywarpx.amrex.the_arena_init_size = 4 * 1024**3
print(f"{TAG}: {N_E} primaries, Ar {args.pressure} Pa ({N_GAS:.3e} m^-3), {MAX_STEPS} steps "
      f"({MAX_STEPS*DT*1e9:.0f} ns), snapshots every {SNAP} steps")
t0 = time.time()
sim.step(MAX_STEPS)
wall = time.time() - t0
print(f"{TAG} DONE: {MAX_STEPS} steps in {wall/60:.1f} min ({1e3*wall/MAX_STEPS:.2f} ms/step)")
