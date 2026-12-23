"""
Magnetron V3.1 - self-consistent RZ PIC-MCC discharge (electrostatic solver ON).

Unlike the test-particle runs, electrons and Ar+ ions here make their own space charge:
the sheath, presheath and plasma potential come out of Poisson's equation, ions fly to
the target and knock out secondary electrons, and the discharge sustains itself.

Model (axisymmetric, r-z):
  * B from FEMM (V3.1 Fusion section, C1 +3000 At, C2 -1450 At), openPMD thetaMode file
  * cathode = z_lo plane (target r < 50 mm and the cooler beyond, both at cathode potential)
  * anode   = r_hi wall, z_hi plane (substrate side) and the grounded shield (embedded boundary)
  * DC supply with ballast resistor: V_target = V_supply - I * R   (sets the operating point)
  * MCC on Ar background: e-Ar elastic, excitation (11.5 eV), ionization (15.76 eV);
    Ar+-Ar elastic + backscatter (Phelps)
  * ion-induced secondary electrons from the cathode with yield gamma (Python callback)
  * seed plasma 1e14 m^-3 over the racetrack
Outputs (<tag>_output/): circuit.csv (V, I, particle counts), fields every --diag-us,
particle snapshots, ion impacts on the target (erosion), checkpoints for restart.

Usage (from the folder with the field file):
    python -u magnetron_rz_pic.py --test-steps 2000          # timing test (~minutes)
    python -u magnetron_rz_pic.py --t-us 15                   # full run
    python -u magnetron_rz_pic.py --t-us 15 --restart <tag>_output/chk/chk001000000   # continue
"""
import os, sys, json, time, argparse
import numpy as np
from pywarpx import picmi, callbacks, particle_containers
import pywarpx
import warnings; warnings.filterwarnings("ignore", message=".*ParticleContainerWrapper.*deprecated.*")

ap = argparse.ArgumentParser()
ap.add_argument("--t-us", type=float, default=15.0, help="simulated time [us]")
ap.add_argument("--test-steps", type=int, default=0, help="only run this many steps and report the speed")
ap.add_argument("--field", default="magnetron_v31_Brz_c2m1450.h5")
ap.add_argument("--xs", default="../warpx-data/MCC_cross_sections/Ar")
ap.add_argument("--suffix", default="")
ap.add_argument("--vsupply", type=float, default=600.0, help="DC supply voltage [V]")
ap.add_argument("--rballast", type=float, default=8000.0, help="ballast resistor [ohm]")
ap.add_argument("--gamma", type=float, default=0.096, help="ion-induced secondary electron yield of the target")
ap.add_argument("--pressure", type=float, default=0.5, help="Ar pressure [Pa]")
ap.add_argument("--tgas", type=float, default=300.0)
ap.add_argument("--dx", type=float, default=4.0e-4, help="cell size [m] (0.4 mm ~ 1.5-2 Debye lengths at the expected 2-5e15 m^-3)")
ap.add_argument("--dt", type=float, default=2.0e-11, help="time step [s] (electron CFL and w_ce*dt < 0.4)")
ap.add_argument("--max-grid", type=int, default=256, help="AMReX max grid size (one box is fastest on one GPU)")
ap.add_argument("--precision", type=float, default=1e-5, help="relative tolerance of the Poisson solve")
ap.add_argument("--rmax", type=float, default=0.080)
ap.add_argument("--zmax", type=float, default=0.060)
ap.add_argument("--seed-density", type=float, default=1.0e14)
ap.add_argument("--ppc", type=int, default=4, help="seed macroparticles per cell (r x z = ppc/2 x 2)")
ap.add_argument("--no-shield", action="store_true")
ap.add_argument("--shield-r", type=float, default=0.060)
ap.add_argument("--shield-z0", type=float, default=0.004)
ap.add_argument("--shield-z1", type=float, default=0.011)
ap.add_argument("--diag-us", type=float, default=0.5, help="field output interval [us]")
ap.add_argument("--snap-us", type=float, default=2.5, help="particle snapshot interval [us]")
ap.add_argument("--ckpt-us", type=float, default=1.0, help="checkpoint interval [us]")
ap.add_argument("--restart", default=None, help="checkpoint directory to restart from")
args = ap.parse_args()

for f in ("electron_scattering.dat", "excitation_1.dat", "ionization.dat", "ion_scattering.dat", "ion_back_scatter.dat"):
    if not os.path.isfile(os.path.join(args.xs, f)):
        sys.exit(f"cross-section file missing: {os.path.join(args.xs, f)}")
if not os.path.isfile(args.field):
    sys.exit(f"field file missing: {args.field} (make it with ansys_fld_to_openpmd.py --geometry rz)")

e, m_e, c, kB, amu = 1.602176634e-19, 9.1093837139e-31, 299792458.0, 1.380649e-23, 1.66053906660e-27
M_AR = 39.948 * amu
N_GAS = args.pressure / (kB * args.tgas)
DT = args.dt
MAX_STEPS = args.test_steps if args.test_steps else int(round(args.t_us * 1e-6 / DT))
step_us = lambda us: max(1, int(round(us * 1e-6 / DT)))
TAG = f"rzpic_{args.t_us:g}us_v31_c2m1450{'' if args.no_shield else '_shield'}{args.suffix}" + ("_timing" if args.test_steps else "")
OUT = f"{TAG}_output"
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20261209)

# ---------------- grid, solver, boundaries ----------------
NR, NZ = [int(np.ceil(L / args.dx / 8.0)) * 8 for L in (args.rmax, args.zmax)]   # AMReX blocking factor 8
args.rmax, args.zmax = NR * args.dx, NZ * args.dx
grid = picmi.CylindricalGrid(
    number_of_cells=[NR, NZ], n_azimuthal_modes=1,
    lower_bound=[0.0, 0.0], upper_bound=[args.rmax, args.zmax],
    lower_boundary_conditions=["none", "dirichlet"], upper_boundary_conditions=["dirichlet", "dirichlet"],
    lower_boundary_conditions_particles=["none", "absorbing"],
    upper_boundary_conditions_particles=["absorbing", "absorbing"],
    warpx_potential_lo_z=-args.vsupply, warpx_potential_hi_z=0.0, warpx_potential_hi_r=0.0,
    warpx_max_grid_size=args.max_grid)
solver = picmi.ElectrostaticSolver(grid=grid, method="Multigrid", required_precision=args.precision,
                                   warpx_self_fields_verbosity=0)

EB_KW = {}
if not args.no_shield:
    _r = "sqrt(x*x+y*y)"
    EB_KW = dict(warpx_embedded_boundary=picmi.EmbeddedBoundary(
        implicit_function=f"min({_r}-{args.shield_r}, min(z-{args.shield_z0}, {args.shield_z1}-z))",
        potential="0."))

# ---------------- species: seed plasma over the racetrack ----------------
seed = (f"{args.seed_density}*(sqrt(x*x+y*y)>0.015)*(sqrt(x*x+y*y)<0.045)*(z>0.0005)*(z<0.010)")
v_e = np.sqrt(2.0 * e / m_e)        # 2 eV electrons (rms per component)
v_i = np.sqrt(0.026 * e / M_AR)     # room-temperature ions
save = dict(warpx_save_particles_at_zlo=1)      # cathode impacts (current, erosion, secondary electrons)
electrons = picmi.Species(particle_type="electron", name="electrons",
                          initial_distribution=picmi.AnalyticDistribution(density_expression=seed, rms_velocity=[v_e] * 3),
                          **save)
ions = picmi.Species(name="ions", charge=e, mass=M_AR,
                     initial_distribution=picmi.AnalyticDistribution(density_expression=seed, rms_velocity=[v_i] * 3),
                     **save)

xs = args.xs
mcc_e = picmi.MCCCollisions(
    name="coll_e", species=electrons, background_density=N_GAS, background_temperature=args.tgas,
    background_mass=M_AR,
    scattering_processes={
        "elastic": {"cross_section": f"{xs}/electron_scattering.dat"},
        "excitation1": {"cross_section": f"{xs}/excitation_1.dat", "energy": 11.5},
        "ionization": {"cross_section": f"{xs}/ionization.dat", "energy": 15.7596112, "species": ions}})
mcc_i = picmi.MCCCollisions(
    name="coll_i", species=ions, background_density=N_GAS, background_temperature=args.tgas,
    scattering_processes={
        "elastic": {"cross_section": f"{xs}/ion_scattering.dat"},
        "elastic_back": {"cross_section": f"{xs}/ion_back_scatter.dat", "scattering_angle_model": "backward"}})

sim_kw = dict(solver=solver, time_step_size=DT, max_steps=MAX_STEPS, verbose=0,
              warpx_collisions=[mcc_e, mcc_i], warpx_used_inputs_file=f"{TAG}_used_inputs", **EB_KW)
if args.restart:
    sim_kw["warpx_amr_restart"] = args.restart
sim = picmi.Simulation(**sim_kw)
layout = picmi.GriddedLayout(n_macroparticle_per_cell=[max(1, args.ppc // 2), 1, 2], grid=grid)
sim.add_species(electrons, layout=layout)
sim.add_species(ions, layout=layout)
sim.add_applied_field(picmi.LoadAppliedField(read_fields_from_path=args.field, load_E=False, load_B=True))

sim.add_diagnostic(picmi.FieldDiagnostic(
    name="fields", grid=grid, period=step_us(args.diag_us),
    data_list=["phi", "rho_electrons", "rho_ions", "Er", "Ez"],
    write_dir=OUT, warpx_format="openpmd", warpx_openpmd_backend="h5"))
sim.add_diagnostic(picmi.ParticleDiagnostic(
    name="snap", period=step_us(args.snap_us), species=[electrons, ions],
    data_list=["position", "momentum", "weighting"],
    write_dir=OUT, warpx_format="openpmd", warpx_openpmd_backend="h5"))
sim.add_diagnostic(picmi.ReducedDiagnostic(diag_type="ParticleNumber", name="counts", period=1000, path=f"{OUT}/"))
if not args.test_steps:
    sim.add_diagnostic(picmi.Checkpoint(period=step_us(args.ckpt_us), write_dir=f"{OUT}/chk", warpx_file_prefix="chk"))

# ---------------- external circuit + secondary electrons (Python callback) ----------------
N_CIRC = max(1, int(round(20e-9 / DT)))   # circuit update / log interval [steps] = 20 ns
TAU_I = 200e-9                     # current smoothing time [s]
R_BINS = np.arange(0.0, args.rmax + 1e-9, 1e-3)
state = dict(V=args.vsupply, I_f=0.0, Qi=0.0, Qse=0.0, Qe=0.0, Qanode_e=0.0, Qanode_i=0.0,
             ero_n=np.zeros(len(R_BINS) - 1), ero_E=np.zeros(len(R_BINS) - 1), n_se=0)
STATE_FILE = f"{OUT}/circuit_state.json"
if args.restart and os.path.isfile(STATE_FILE):
    st = json.load(open(STATE_FILE))
    state.update(V=st["V"], I_f=st["I_f"], n_se=st.get("n_se", 0))
    if os.path.isfile(f"{OUT}/erosion.npz"):
        z = np.load(f"{OUT}/erosion.npz"); state["ero_n"], state["ero_E"] = z["ions"], z["energy_eV"]
CSV = f"{OUT}/circuit.csv"
if not (args.restart and os.path.isfile(CSV)):
    open(CSV, "w").write("step,t_us,V_target,I_inst_mA,I_filt_mA,electrons_macro,ions_macro,se_emitted\n")

buf = particle_containers.ParticleBoundaryBufferWrapper()
ewrap = particle_containers.ParticleContainerWrapper("electrons")
iwrap = particle_containers.ParticleContainerWrapper("ions")

def _cat(lst):
    out = [np.asarray(a.get() if hasattr(a, "get") else a) for a in lst]
    return np.concatenate(out) if out else np.zeros(0)

def _get(species, boundary, comp):
    return _cat(buf.get_particle_boundary_buffer(species, boundary, comp, 0))

def _n(species, boundary):
    return buf.get_particle_boundary_buffer_size(species, boundary)

def circuit_and_secondaries():
    wx = pywarpx.libwarpx.libwarpx_so.get_instance()
    step = wx.getistep(0)
    # ions on the cathode -> current, erosion record, secondary electrons
    if _n("ions", "z_lo"):
        r, th, w = _get("ions", "z_lo", "r"), _get("ions", "z_lo", "theta"), _get("ions", "z_lo", "w")
        ux, uy, uz = _get("ions", "z_lo", "ux"), _get("ions", "z_lo", "uy"), _get("ions", "z_lo", "uz")
        state["Qi"] += e * w.sum()
        Ei = 0.5 * M_AR * (ux**2 + uy**2 + uz**2) / e
        state["ero_n"] += np.histogram(r, R_BINS, weights=w)[0]
        state["ero_E"] += np.histogram(r, R_BINS, weights=w * Ei)[0]
        emit = rng.uniform(size=len(w)) < args.gamma
        k = int(emit.sum())
        if k:
            E = np.clip(rng.gamma(2.0, 1.5, k), 0.2, 20.0)
            ct = np.sqrt(rng.uniform(0, 1, k)); stt = np.sqrt(1 - ct**2); ps = rng.uniform(0, 2 * np.pi, k)
            v = np.sqrt(2 * E * e / m_e)
            rr, tt = r[emit], th[emit]
            ewrap.add_particles(x=rr * np.cos(tt), y=rr * np.sin(tt), z=np.full(k, 1e-6),
                                ux=v * stt * np.cos(ps), uy=v * stt * np.sin(ps), uz=v * ct, w=w[emit])
            state["Qse"] += e * w[emit].sum(); state["n_se"] += k
    if _n("electrons", "z_lo"):
        state["Qe"] += e * _get("electrons", "z_lo", "w").sum()
    buf.clear_buffer()

    if step % N_CIRC == 0 and step > 0:
        Tw = N_CIRC * DT
        I = (state["Qi"] + state["Qse"] - state["Qe"]) / Tw          # cathode current [A]
        a = min(1.0, Tw / TAU_I)
        state["I_f"] += a * (I - state["I_f"])
        state["V"] = float(np.clip(args.vsupply - state["I_f"] * args.rballast, 50.0, args.vsupply))
        wx.set_potential_on_domain_boundary(potential_lo_z=f"{-state['V']:.4f}")
        ne, ni = ewrap.get_particle_count(), iwrap.get_particle_count()
        with open(CSV, "a") as fh:
            fh.write(f"{step},{step*DT*1e6:.4f},{state['V']:.2f},{I*1e3:.4f},{state['I_f']*1e3:.4f},{ne},{ni},{state['n_se']}\n")
        state["Qi"] = state["Qse"] = state["Qe"] = 0.0
        if step % (10 * N_CIRC) == 0:
            json.dump(dict(step=step, V=state["V"], I_f=state["I_f"], n_se=state["n_se"]), open(STATE_FILE, "w"))
            np.savez(f"{OUT}/erosion.npz", r_edges_m=R_BINS, ions=state["ero_n"], energy_eV=state["ero_E"])
        print(f"CIRCUIT t={step*DT*1e6:8.3f} us  V={state['V']:7.1f} V  I={state['I_f']*1e3:8.3f} mA  "
              f"e={ne}  i={ni}", flush=True)

callbacks.installafterstep(circuit_and_secondaries)

json.dump(dict(vars(args), TAG=TAG, NR=NR, NZ=NZ, DT=DT, MAX_STEPS=MAX_STEPS, n_gas_m3=N_GAS,
               cathode="z_lo plane", anode="r_hi, z_hi, shield EB", circuit="V = Vs - I R"),
          open(f"{TAG}_manifest.json", "w"), indent=2, default=str)

sim.initialize_inputs()
print(f"{TAG}: RZ {NR} x {NZ} cells ({args.dx*1e3:.2f} mm), dt {DT:.1e} s, {MAX_STEPS} steps "
      f"({MAX_STEPS*DT*1e6:.2f} us), Vs {args.vsupply:.0f} V, R {args.rballast:.0f} ohm, gamma {args.gamma}", flush=True)
t0 = time.time()
# on a restart, run only the steps that remain up to --t-us (sim.step counts steps from now)
import re as _re
START = int(_re.search(r"(\d+)$", args.restart.rstrip("/")).group(1)) if args.restart else 0
LEFT = max(MAX_STEPS - START, 0)
print(f"starting at step {START}, running {LEFT} more steps to step {MAX_STEPS}", flush=True)
if LEFT:
    sim.step(LEFT)
wall = time.time() - t0
print(f"{TAG} DONE: {LEFT} steps in {wall/60:.1f} min ({1e3*wall/max(LEFT,1):.2f} ms/step)")
if args.test_steps:
    full = int(round(15e-6 / DT))
    print(f"TIMING: {1e3*wall/MAX_STEPS:.2f} ms/step  ->  15 us ({full} steps) would take about "
          f"{wall/MAX_STEPS*full/3600:.1f} h at the current particle count (grows as the plasma builds up)")
