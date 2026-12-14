# Magnetron V3.1

Electromagnet-driven DC magnetron for a Ø100 mm copper target. Two coils:
C1 (inner, main field) and C2 (outer, opposite direction, sets the field balance).

**Final operating point:** C1 = +3000 At, C2 = −1450 At.

## Key results

| Simulation | Tool | Result |
|---|---|---|
| Magnetic field, 3D vs 2D | Ansys Maxwell 3D (student), FEMM 4.2 | Agree within 0.9 mT RMS over the target |
| Field at final point | FEMM (Fusion section) | Racetrack r = 30.87 mm, B∥ = 60.7 mT, axis null 79.5 mm, steel 1.43 T |
| Electron trapping, collisionless | WarpX 3D, test particles, 1200 ns | V3.1 87.6 % vs design v2 2.0 % (C2 = −1800 At) |
| Coil sweeps | WarpX 3D, 2000 e per run | C2 = −1450 At: 94.1 ± 0.5 % trapped, full edge band; trapping saturates above C1 ≈ 3000 At |
| Argon collisions (MCC), 0.5 Pa | WarpX 3D + MCC, 200 primaries, 800 ns | 13.6 ionizations per electron, 29.4 eV per ion pair, ionization peak r = 31 mm |
| Grounded shield ring (Stage A) | WarpX 3D, embedded boundary | No effect on trapping (94.10 % both); ionization within 1 % |
| Self-consistent discharge | WarpX RZ PIC-MCC | **In progress** – results will be added after the full 10 µs run |

All particle results are numerical predictions; nothing here is experimentally validated yet.

## Where things are

| Path | Contents |
|---|---|
| `docs/magnetron-v3.1/` | Milestone and preliminary-results reports (PDF), earlier milestone notes |
| `cad/magnetron-v3.1/` | Magnetron assembly STEP, reactor attachment assembly v1–v3 STEP, Fusion r–z section (DXF), STEP review scripts and section images (`step_review/`) |
| `simulation/femm/magnetron-v3.1/` | FEMM model, summaries and target line scans for every coil setting |
| `simulation/femm/magnetron-v3.1/field_export/` | FEMM r–z field grids (`*_grid.fld`) for every coil setting, and the RZ openPMD field file used by WarpX RZ runs |
| `analysis/magnetic-field/maxwell-vs-femm-v3.1/` | Maxwell 3D vs FEMM comparison |
| `simulation/plasma/warpx-magnetron-v3.1/scripts/` | Every script of the chain: FEMM Lua, field export to openPMD, WarpX ensemble / MCC / RZ PIC runs, analysis, figures, data export |
| `simulation/plasma/warpx-magnetron-v3.1/results/` | Per-run analysis outputs: manifests, used inputs, trapping vs launch radius, losses, sweep and MCC summaries |
| `…/results/shield_stageA/` | Complete shield Stage A runs including the raw WarpX dumps: trapping run (2000 e, 1200 ns), MCC run (200 e, 400 ns), short check run |
| `analysis/figures/magnetron-v3.1/` | Final figures 01–06 (PNG + PDF) |
| `data/processed/magnetron-v3.1/` | `Magnetron_V31_simulation_data.xlsx` plus one CSV per sheet – the numbers behind every figure |

## Not in the repository

Large and regenerable files are left out (see `.gitignore`): WarpX particle and field dumps (`.h5`) except the shield Stage A runs, checkpoints,
3D field files (~0.6 GB each, over GitHub's 100 MB file limit; rebuilt from the `.fld` grids by `ansys_fld_to_openpmd.py`), FEMM `.ans` solutions, and run logs.
They are rebuilt by the scripts.

## Rerunning

Environment: WSL2 Ubuntu 24.04, WarpX 26.10 built from source (CUDA, double precision, embedded boundaries,
openPMD, Python/PICMI, dimensions `3;RZ`), FEMM 4.2 run headless from Lua.
Copy `scripts/` and the field grid into one working folder, then e.g.:

- `bash run_v31.sh 500 2000` – FEMM → 3D field → WarpX trapping run → analysis
- `bash run_v31_c2sweep.sh`, `bash run_v31_c1sweep.sh` – coil sweeps
- `bash run_v31_mcc.sh` – collisions
- `bash run_v31_shield.sh` – shield Stage A
- `bash run_v31_rz.sh full 10` (or `restart 10 <checkpoint>`) – self-consistent RZ discharge
- `python3 make_figures_v31.py`, `python3 make_data_export.py`, `python3 make_plasma_figures.py` – figures and data tables
