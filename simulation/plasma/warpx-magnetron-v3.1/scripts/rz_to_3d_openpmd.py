"""Turn an axisymmetric FEMM grid export (x=r, y=0, z, Bx=Br, By=0, Bz; mm / tesla)
into a 3D Cartesian openPMD B-field file for WarpX (same layout as npz_to_openpmd_B.py).

Usage: python rz_to_3d_openpmd.py magnetron_v31_fusion_ext_grid.fld magnetron_v31_B3d.h5
       [--half-width 0.08] [--zmax 0.095] [--step 0.0005]
z = 0 is the target face (as in the FEMM export).
"""
import argparse
import numpy as np
import openpmd_api as io

ap = argparse.ArgumentParser()
ap.add_argument("fld"); ap.add_argument("out")
ap.add_argument("--half-width", type=float, default=0.08, help="x/y half-width [m]")
ap.add_argument("--zmax", type=float, default=0.095, help="top of the file [m]")
ap.add_argument("--step", type=float, default=0.0005, help="grid step [m]")
a = ap.parse_args()

d = np.loadtxt(a.fld, comments="%")
r_mm, z_mm = np.unique(np.round(d[:, 0], 6)), np.unique(np.round(d[:, 2], 6))
nr, nz = len(r_mm), len(z_mm)
assert nr * nz == len(d), "grid is not complete"
order = np.lexsort((d[:, 2], d[:, 0]))          # r-major, z-minor
Br = d[order, 3].reshape(nr, nz); Bz = d[order, 5].reshape(nr, nz)
r, z = r_mm * 1e-3, z_mm * 1e-3
print(f"RZ grid: r 0..{r[-1]*1e3:.1f} mm ({nr}), z {z[0]*1e3:.1f}..{z[-1]*1e3:.1f} mm ({nz})")

n_xy = int(round(2 * a.half_width / a.step)) + 1
n_z = int(round(a.zmax / a.step)) + 1
x = np.round(np.linspace(-a.half_width, a.half_width, n_xy), 12)
zz = np.round(np.linspace(0.0, a.zmax, n_z), 12)
X, Y = np.meshgrid(x, x, indexing="ij")
R = np.hypot(X, Y)
if R.max() > r[-1] + 1e-9 or zz[-1] > z[-1] + 1e-9:
    raise SystemExit(f"3D box needs r up to {R.max()*1e3:.1f} mm and z up to {zz[-1]*1e3:.1f} mm, "
                     f"the FEMM grid only reaches r {r[-1]*1e3:.1f} mm, z {z[-1]*1e3:.1f} mm")
with np.errstate(invalid="ignore", divide="ignore"):
    cx = np.where(R > 0, X / R, 0.0); cy = np.where(R > 0, Y / R, 0.0)

Bx3 = np.empty((n_xy, n_xy, n_z)); By3 = np.empty_like(Bx3); Bz3 = np.empty_like(Bx3)
for k, zk in enumerate(zz):                       # bilinear in (r, z)
    j = min(np.searchsorted(z, zk, side="right") - 1, nz - 2); w = (zk - z[j]) / (z[j + 1] - z[j])
    br = (1 - w) * Br[:, j] + w * Br[:, j + 1]; bz = (1 - w) * Bz[:, j] + w * Bz[:, j + 1]
    brk = np.interp(R, r, br)
    Bx3[:, :, k] = brk * cx; By3[:, :, k] = brk * cy; Bz3[:, :, k] = np.interp(R, r, bz)

series = io.Series(a.out, io.Access.create)
it = series.iterations[0]
it.time, it.dt, it.time_unit_SI = 0.0, 0.0, 1.0
B = it.meshes["B"]
B.geometry = io.Geometry.cartesian
B.axis_labels = ["x", "y", "z"]
B.grid_spacing = [a.step] * 3
B.grid_global_offset = [float(x[0]), float(x[0]), 0.0]
B.grid_unit_SI = 1.0
B.data_order = "C"
B.unit_dimension = {io.Unit_Dimension.M: 1.0, io.Unit_Dimension.I: -1.0, io.Unit_Dimension.T: -2.0}
for name, arr in (("x", Bx3), ("y", By3), ("z", Bz3)):
    c = B[name]; c.position = [0.0, 0.0, 0.0]; c.unit_SI = 1.0
    c.reset_dataset(io.Dataset(arr.dtype, arr.shape)); c.store_chunk(np.ascontiguousarray(arr))
series.flush(); series.close()
i0 = n_xy // 2
print(f"Wrote {a.out}: shape {Bx3.shape}, spacing {a.step} m, offset [{x[0]}, {x[0]}, 0.0]")
for rr in (0.0, 0.020, 0.030, 0.040):
    ii = i0 + int(round(rr / a.step)); k1 = int(round(0.001 / a.step))
    print(f"  check (x={rr*1e3:4.0f} mm, y=0, z=1 mm): Bx={Bx3[ii,i0,k1]*1e3:7.2f} mT  Bz={Bz3[ii,i0,k1]*1e3:7.2f} mT")
