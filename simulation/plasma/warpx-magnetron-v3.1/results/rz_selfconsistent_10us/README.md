# Self-consistent RZ PIC-MCC run, 10 µs

Magnetron V3.1, C1 = +3000 At, C2 = −1450 At, Ar 0.5 Pa, 300 K, grounded shield ring,
600 V supply through 8 kΩ, ion-induced secondary yield γ = 0.096.
Grid r 0–80 mm × z 0–60 mm, 0.4 mm cells, dt = 20 ps, 500 000 steps.
Run 2026-12-15 on Google Cloud (spot Tesla V100, WarpX 26.10, double precision): 2 h 06 min.

| File | Contents |
|---|---|
| `circuit.csv` | every 20 ns: time, cathode voltage, instantaneous and filtered current, macro-particle counts, emitted secondaries |
| `counts.txt` | WarpX particle-number diagnostic (macro-particles and physical weights) every 1000 steps |
| `erosion.npz` | ion impacts on the target face: r bin edges (m), ion count and summed ion energy (eV) per 1 mm bin |
| `fields/openpmd_*.h5` | φ, E, ρ_electrons, ρ_ions every 0.5 µs (openPMD, RZ thetaMode) |
| `rzpic_progress.txt` | progress lines of the run log |
| `*_manifest.json` | run settings |

Result at 10 µs: 212 V, 48.5 mA (still drifting slowly, ~4 V/µs). Peak electron density
≈ 2×10¹⁶ m⁻³ at r ≈ 32 mm, 1.4–3 mm above the target. Erosion peak r = 32.5 mm.
Known limitation: the plasma reaches the top of the domain (z = 60 mm) at late times.
Figures: `analysis/figures/magnetron-v3.1/13–18`. Tables: `data/processed/magnetron-v3.1/RZ_*`.
