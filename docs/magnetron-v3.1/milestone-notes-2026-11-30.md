# Magnetron V3.1 - milestone 2026-11-30

**Result:** V3.1 keeps 87.6 % of test electrons in the volume after 1200 ns (v2: 2.0 %),
late-time loss time ~24 us (v2: 367 ns). WarpX 3D, 500 electrons, collisionless, 400 V / 1 mm sheath,
C1 = +3000 At, C2 = -1800 At.
**C2 sweep (-1200 .. -2400 At):** best near **C2 = -1500 At**; **fine sweep (-1300 .. -1700 At, 2000 e):**
**recommended operating point C2 = -1450 At (3.85 A with 377 turns): 94.1 % trapped, no target-edge losses,
100 At clear of where edge losses begin** (tables below). Full write-up: `Magnetron_V3.1_milestone.pdf`
(live doc: https://claude.ai/artifact/MSRrTkWpUbgp7p2RhVVY5w).

## Folders
| Folder | Contents |
|---|---|
| `geometry/` | Fusion assembly STEP (component names fixed), YZ section DXF used by FEMM, picture of the cleaned FEMM geometry |
| `field_femm/` | FEMM model `.fem`, FEMM grids/summaries for every C2 value in `c2_sweep/`, RZ field grid `.fld` (r 0-110, z 0-100 mm from the target face, 0.25 mm), summary, line scan 1 mm above the target, `magnetron_B.h5` (RZ openPMD, r 0-75 mm, for WarpX RZ builds) |
| `field_validation/` | Maxwell 3D vs FEMM line scans (z = 53 mm assembly = 1 mm above target) and comparison plots |
| `results_warpx/` | 500-gyro and 50-gyro V3.1 ensembles (analysis, survivors, losses, snapshots, inputs), v2 reference, V3.1 vs v2 plot, coarse C2 sweep (`c2_sweep/`, 500 e) and fine C2 sweep (`c2_fine_sweep/`, 2000 e) with summary plots + CSVs |
| `scripts/` | Everything to rerun the chain (see below) |

## Rerun (WSL, copy `scripts/` + `field_femm/*_grid.fld` into ~/warpx_magnetron)
- `bash run_v31.sh 500 500` - FEMM (skipped if done) -> 3D field (~0.63 GB, rebuilt, not stored here) -> WarpX -> analysis
- `bash run_v31_c2sweep.sh` - same for C2 = -1200, -1500, -2100, -2400 At, then `v31_c2_sweep_summary.py`
- FEMM: `D:\femm42\bin\femm.exe`, run headless from the scripts; WarpX venv: `~/venvs/warpx-gpu`

## Coil winding (1.00 mm wire, ideal layer winding)
C1: 500 turns x 6.000 A = 3000 At (86 W at 80 C) | C2: 377 turns x 4.775 A = 1800 At (91 W at 80 C)

## Limits
Collisionless test electrons, sheath-only E field, no grounded shield/anode in the model, axisymmetric field
(Maxwell 3D with the real water slot agrees within 0.9 mT RMS). Measures the magnetic trap, not plasma performance.

## C2 sweep (C1 = +3000 At, 500 electrons, 1200 ns)
| C2 [At] | trapped | target edge 48-52 mm | lost through top | flux return | axis null |
|---|---|---|---|---|---|
| -1200 | 92.0 % | 98 % | 3.2 % | 0.60 | 98 mm |
| **-1500** | **95.6 %** | **100 %** | **1.8 %** | 0.80 | 77 mm |
| -1800 | 87.6 % | 30 % | 8.8 % | 1.04 | 64 mm |
| -2100 | 80.2 % | 0 % | 16.2 % | 1.31 | 55 mm |
| -2400 | 74.8 % | 0 % | 21.8 % | 1.62 | 49 mm |
At -1500 At the real C2 winding (377 turns) needs 3.98 A.

## Fine C2 sweep (C1 = +3000 At, 2000 electrons, 1200 ns, statistical error +-0.5 %)
| C2 [At] | trapped | target edge 48-52 mm (174 e) | near axis 0-8 mm (65 e) | out through walls | flux return |
|---|---|---|---|---|---|
| -1300 | 93.4 % | 100 % | 11 % | 2.9 % | 0.66 |
| -1400 | 93.6 % | 99.4 % | 28 % | 2.4 % | 0.73 |
| **-1450** | **94.1 %** | **100 %** | 31 % | 2.3 % | 0.76 |
| -1500 | 94.1 % | 99.4 % | 34 % | 2.2 % | 0.80 |
| -1550 | 93.3 % | 90.2 % | 42 % | 2.8 % | 0.84 |
| -1600 | 92.1 % | 77.6 % | 46 % | 3.7 % | 0.88 |
| -1700 | 90.8 % | 55.2 % | 57 % | 5.3 % | 0.95 |
Recommended: C2 = -1450 At = 3.85 A with the 377-turn winding.
