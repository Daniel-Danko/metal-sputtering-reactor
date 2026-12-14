# FEMM field export, Magnetron V3.1

`magnetron_v31_<setting>_grid.fld` – B field sampled from the FEMM solution on a regular r–z grid.

- Grid: r = 0–110 mm, z = 0–100 mm above the target face, 0.25 mm spacing
- Columns: `x y z Bx By Bz` with x = r [mm], y = 0, z [mm], Bx = B_r [T], Bz = B_z [T]
- Settings: `c2mNNNN` = C1 +3000 At, C2 −NNNN At; `c1pAAAA_c2mBBBB` = C1 +AAAA At, C2 −BBBB At;
  `fusion` / `fusion_ext` = earlier Fusion-section reference models
- **Final operating point: `magnetron_v31_c2m1450_grid.fld`**

`magnetron_v31_Brz_c2m1450.h5` – the final-point field converted to openPMD (RZ, thetaMode m = 0),
loaded by `magnetron_rz_pic.py`.

3D Cartesian openPMD files for the 3D WarpX runs (~0.6 GB each) are not stored; rebuild them with
`ansys_fld_to_openpmd.py magnetron_v31_c2m1450_grid.fld out.h5 --length-unit mm`
(add `--geometry rz` for the RZ form).
