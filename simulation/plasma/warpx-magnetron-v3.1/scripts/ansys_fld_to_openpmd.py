#!/usr/bin/env python3
"""
Convert an Ansys Maxwell field export (.fld, "Export on grid" from the Fields
Calculator) of the magnetic flux density B into an openPMD file that WarpX can
load with

    warpx.B_ext_grid_init_style        = read_from_file
    warpx.read_fields_from_path         = magnetron_B.h5
or
    particles.B_ext_particle_init_style = read_from_file
    particles.read_fields_from_path     = magnetron_B.h5

Two output geometries:
  --geometry rz  : from a Maxwell 2D RZ model (or a 3D model exported on the
                   y = 0 half-plane). X is taken as r, Z as z. Written as openPMD
                   thetaMode (m = 0 only), components r, t, z, shape (1, Nr, Nz).
                   Use with a WarpX RZ build.
  --geometry 3d  : from a 3D model exported on a 3D box grid. Written as openPMD
                   cartesian, components x, y, z, shape (Nx, Ny, Nz).

Requirements:  numpy, openpmd-api  (pip install openpmd-api)
Without openpmd-api the script still parses the file and writes a .npz copy so
you can inspect the grid (--npz-only).

Typical Maxwell export (Fields Calculator):
  Quantity B  ->  Export...  ->  "Calculate grid points", choose Min / Max /
  Spacing, Cartesian. For 2D RZ export on the XZ plane (Y = 0).
  Keep the grid uniform (constant spacing per axis): WarpX expects that.

Examples:
  python ansys_fld_to_openpmd.py B_rz.fld magnetron_B.h5 --geometry rz --z-shift -52mm --flip-z
  python ansys_fld_to_openpmd.py B_3d.fld magnetron_B_3d.h5 --geometry 3d
"""
import argparse
import re
import sys
import numpy as np

UNITS = {"m": 1.0, "cm": 1e-2, "mm": 1e-3, "um": 1e-6, "in": 0.0254, "mil": 2.54e-5, "meter": 1.0}


def parse_length(s):
    m = re.fullmatch(r"\s*([-+0-9.eE]+)\s*([a-zA-Z]*)\s*", s)
    if not m:
        raise ValueError(f"cannot parse length '{s}'")
    return float(m.group(1)) * UNITS.get(m.group(2) or "m", 1.0)


def read_fld(path, length_unit=None):
    """Return (xyz [N,3] in metres, B [N,3] in tesla, detected unit)."""
    header, rows = [], []
    num = re.compile(r"^[\s,;]*[-+0-9.]")
    with open(path, "r", errors="replace") as f:
        for line in f:
            if num.match(line):
                vals = re.split(r"[\s,;]+", line.strip())
                try:
                    v = [float(x) for x in vals if x != ""]
                except ValueError:
                    header.append(line)
                    continue
                if len(v) >= 6:
                    rows.append(v[:6])
            else:
                header.append(line)
    if not rows:
        sys.exit("No numeric rows with 6 columns (x y z Bx By Bz) found. Did you export a vector quantity?")
    a = np.asarray(rows, float)
    unit = length_unit
    if unit is None:
        txt = " ".join(header)
        m = re.search(r"[-+0-9.]+\s*(mm|cm|um|mil|in|meter|m)\b", txt)
        unit = m.group(1) if m else "m"
    scale = UNITS[unit]
    return a[:, :3] * scale, a[:, 3:6], unit, header


def to_grid(coords, values, axes):
    """Place scattered-but-gridded points onto a regular array along the given axes."""
    ticks, idx = [], []
    for ax in axes:
        c = coords[:, ax]
        span = c.max() - c.min()
        tol = max(span, 1e-12) * 1e-6
        u = np.unique(np.round(c / tol) * tol)
        if len(u) > 1:                       # snap ticks onto an exact uniform grid
            n = len(u); u = u[0] + (u[-1] - u[0]) * np.arange(n) / (n - 1)
            u = np.round(u, 12)
        if len(u) > 1:
            d = np.diff(u)
            if d.max() - d.min() > 1e-3 * d.mean():
                print(f"WARNING: axis {ax} spacing is not uniform (min {d.min():.3e}, max {d.max():.3e} m)")
        ticks.append(u)
        idx.append(np.clip(np.searchsorted(u, c - tol / 2), 0, len(u) - 1))
    shape = tuple(len(t) for t in ticks)
    out = np.full(shape + (values.shape[1],), np.nan)
    out[tuple(idx)] = values
    missing = np.isnan(out[..., 0]).sum()
    if missing:
        print(f"WARNING: {missing} grid points missing from the export, set to 0 T")
        out = np.nan_to_num(out)
    return ticks, out


def write_openpmd(path, geometry, ticks, comps, labels):
    import openpmd_api as io
    series = io.Series(path, io.Access.create)
    series.set_software("ansys_fld_to_openpmd.py")
    it = series.iterations[0]
    it.time = 0.0
    it.dt = 1.0
    it.time_unit_SI = 1.0
    B = it.meshes["B"]
    # spacing from the full span (not from two rounded neighbours), rounded to 1e-12 m
    spacing = [round(float(t[-1] - t[0]) / (len(t) - 1), 12) if len(t) > 1 else 1.0 for t in ticks]
    offset = [float(t[0]) for t in ticks]
    if geometry == "rz":
        B.geometry = io.Geometry.thetaMode
        B.geometry_parameters = "m=0"
    else:
        B.geometry = io.Geometry.cartesian
    B.axis_labels = labels
    B.grid_spacing = spacing
    B.grid_global_offset = offset
    B.grid_unit_SI = 1.0
    B.data_order = "C"
    B.unit_dimension = {io.Unit_Dimension.M: 1, io.Unit_Dimension.I: -1, io.Unit_Dimension.T: -2}
    for name, arr in comps.items():
        arr = np.ascontiguousarray(arr, dtype=np.float64)
        rc = B[name]
        rc.position = [0.0] * len(labels)
        rc.unit_SI = 1.0
        rc.reset_dataset(io.Dataset(arr.dtype, arr.shape))
        rc.store_chunk(arr)
    series.flush()
    del series


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fld")
    ap.add_argument("out", help="output .h5 (or .bp) file")
    ap.add_argument("--geometry", choices=["rz", "3d"], required=True)
    ap.add_argument("--length-unit", choices=list(UNITS), help="override unit of the coordinates in the .fld")
    ap.add_argument("--z-shift", default="0m", help="added to z after reading, e.g. -52mm to put the target face at z=0")
    ap.add_argument("--flip-z", action="store_true", help="mirror z (and Bz) so the plasma side is +z")
    ap.add_argument("--scale", type=float, default=1.0, help="multiply B (e.g. to test other coil currents in a linear model)")
    ap.add_argument("--npz-only", action="store_true", help="skip openPMD, only write <out>.npz")
    a = ap.parse_args()

    xyz, B, unit, header = read_fld(a.fld, a.length_unit)
    B = B * a.scale
    print(f"read {len(xyz)} points, coordinate unit '{unit}'")
    if a.flip_z:
        xyz[:, 2] *= -1
        B[:, 2] *= -1
    xyz[:, 2] += parse_length(a.z_shift)

    if a.geometry == "rz":
        if np.ptp(xyz[:, 1]) > 1e-9:
            sys.exit("RZ needs a plane export with y = const (use the XZ plane, Y = 0).")
        if xyz[:, 0].min() < -1e-9:
            print("WARNING: negative x found, keeping only x >= 0 (r >= 0)")
            keep = xyz[:, 0] >= -1e-9
            xyz, B = xyz[keep], B[keep]
        if xyz[:, 0].min() > 1e-9:
            print("WARNING: grid does not start at r = 0; WarpX RZ domains start at the axis")
        ticks, g = to_grid(xyz, B, axes=(0, 2))          # (Nr, Nz, 3)
        comps = {"r": g[None, :, :, 0], "t": g[None, :, :, 1], "z": g[None, :, :, 2]}
        labels = ["r", "z"]
    else:
        ticks, g = to_grid(xyz, B, axes=(0, 1, 2))       # (Nx, Ny, Nz, 3)
        comps = {"x": g[..., 0], "y": g[..., 1], "z": g[..., 2]}
        labels = ["x", "y", "z"]

    for lab, t in zip(labels, ticks):
        print(f"  {lab}: {len(t)} points, {t[0]*1e3:.3f} .. {t[-1]*1e3:.3f} mm, step {((t[-1]-t[0])/(len(t)-1) if len(t)>1 else 0)*1e3:.6f} mm")
    bmag = np.sqrt(sum(c ** 2 for c in comps.values()))
    print(f"  |B| max {bmag.max()*1e3:.1f} mT")

    np.savez(a.out + ".npz", **{f"B{k}": v for k, v in comps.items()},
             **{f"axis_{l}": t for l, t in zip(labels, ticks)})
    if a.npz_only:
        print(f"wrote {a.out}.npz")
        return
    try:
        write_openpmd(a.out, a.geometry, ticks, comps, labels)
        print(f"wrote {a.out} (openPMD, {'thetaMode m=0' if a.geometry=='rz' else 'cartesian'})")
    except ImportError:
        print("openpmd-api not installed: pip install openpmd-api   (wrote only the .npz)")


if __name__ == "__main__":
    main()
