"""Export key V3.1 simulation data to one Excel workbook + CSVs (data_export/)."""
import json, glob, numpy as np, pandas as pd, h5py
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, PatternFill, Alignment
E_CH = 1.602176634e-19
OUT = "data_export/"
sheets = {}   # name -> (description, DataFrame)

# ---- 1. Field along the target (z = 1 mm)
d = pd.read_csv("magnetron_v31_c2m1450_line_z1.csv")
d.columns = ["r_mm", "Br_T", "Bz_T"]
f = pd.DataFrame({"r_mm": d.r_mm, "B_parallel_mT": d.Br_T*1e3, "B_perp_mT": d.Bz_T*1e3,
                  "B_mag_mT": np.hypot(d.Br_T, d.Bz_T)*1e3})
sheets["Field_target_z1mm"] = ("FEMM field 1 mm above the target face, final config C1 +3000 At / C2 -1450 At. B_parallel = Br (along the face), B_perp = Bz (normal). Racetrack where B_perp = 0.", f)

# ---- 2. Field map r-z
g = np.loadtxt("magnetron_v31_c2m1450_grid.fld", comments="%")
fm = pd.DataFrame({"r_mm": g[:,0], "z_mm": g[:,2], "Br_mT": g[:,3]*1e3, "Bz_mT": g[:,5]*1e3})
fm["B_mag_mT"] = np.hypot(fm.Br_mT, fm.Bz_mT)
fm.round(5).to_csv(OUT+"field_map_rz_0p25mm_full.csv", index=False)
fm2 = fm[(np.isclose(fm.r_mm*2 % 1, 0)) & (np.isclose(fm.z_mm*2 % 1, 0))].reset_index(drop=True)
sheets["Field_map_rz"] = ("FEMM r-z field map, final config, 0.5 mm grid (full 0.25 mm grid in field_map_rz_0p25mm_full.csv). z measured from target face. Long format: pivot on r_mm/z_mm for heatmaps.", fm2.round(4))

# ---- 3. Field summary per coil setting
rows = []
for s in sorted(glob.glob("magnetron_v31_c*_summary.txt")):
    t = open(s).read()
    import re
    num = lambda p: float(re.search(p, t).group(1)) if re.search(p, t) else np.nan
    rows.append({"setting": s.replace("magnetron_v31_","").replace("_summary.txt",""),
                 "C1_At": num(r"C1=([-\d.]+)"), "C2_At": num(r"C2=([-\d.]+)"),
                 "racetrack_r_mm": num(r"racetrack.*?r = ([\d.]+)"), "B_par_race_mT": num(r"B_parallel = ([\d.]+)"),
                 "B_par_max_mT": num(r"max B_parallel on target: ([\d.]+)"), "r_B_par_max_mm": num(r"max B_parallel.*?at r = ([\d.]+)"),
                 "flux_return_frac": num(r"flux return.*?: ([\d.]+)"), "axis_null_mm": num(r"axis null.*?: ([\d.]+)"),
                 "steel_peak_T": num(r"steel.*?([\d.]+) T")})
fs = pd.DataFrame(rows).sort_values(["C1_At","C2_At"]).reset_index(drop=True)
sheets["Field_per_setting"] = ("FEMM key numbers for every coil setting that was solved.", fs)

# ---- 4. Trapping totals for all ensemble runs
def trap(tag):
    d = pd.read_csv(tag+"_analysis/trapping_vs_r0.csv")
    return d, (d.n*d.trapped_fraction).sum()/d.n.sum(), int(d.n.sum())
runs = [("v2 design", "ensemble_500g_500e_v2", "design compare", np.nan, -1800),
        ("V3.1", "ensemble_500g_500e_v31", "design compare / coarse C2", 3000, -1800)]
for c2 in [1200,1500,2100,2400]: runs.append((f"C2 -{c2}", f"ensemble_500g_500e_v31_c2m{c2}", "coarse C2", 3000, -c2))
for c2 in [1300,1400,1450,1500,1550,1600,1700]: runs.append((f"C2 -{c2}", f"ensemble_500g_2000e_v31_c2m{c2}", "fine C2", 3000, -c2))
for c1,c2 in [(1000,483),(1500,725),(2000,967),(2500,1208),(3500,1692)]: runs.append((f"C1 {c1}", f"ensemble_500g_2000e_v31_c1p{c1}_c2m{c2}", "C1 sweep", c1, -c2))
runs.append(("C1 3000 (= C2 -1450)", "ensemble_500g_2000e_v31_c2m1450", "C1 sweep", 3000, -1450))
runs.append(("Final + shield", "ensemble_500g_2000e_v31_c2m1450_shield", "shield Stage A", 3000, -1450))
tr, wide = [], {}
for lab, tag, grp, c1, c2 in runs:
    d, fr, n = trap(tag)
    se = np.sqrt(fr*(1-fr)/n)
    tr.append({"run": lab, "group": grp, "C1_At": c1, "C2_At": c2, "electrons": n, "time_ns": 1200,
               "trapped_pct": round(fr*100,2), "stat_err_pct": round(se*100,2), "source_tag": tag})
    wide[lab] = d.trapped_fraction.values*100
tr = pd.DataFrame(tr)
sheets["Trapping_all_runs"] = ("Collisionless trapping after 1200 ns for every ensemble run. stat_err = binomial 1-sigma. Group tells you which sweep it belongs to.", tr)
for grp, nm in [("fine C2","C2_sweep_fine"),("C1 sweep","C1_sweep")]:
    pass
c2s = pd.read_csv("v31_c2_sweep_summary.csv").sort_values("C2_At", ascending=False)
c2s = c2s.rename(columns={"surv_100ns":"trapped_100ns_frac","surv_end":"trapped_1200ns_frac","edge_48_52mm":"trapped_edge_48_52mm_frac",
     "core_8_48mm":"trapped_core_8_48mm_frac","axis_0_8mm":"trapped_axis_0_8mm_frac","target_face":"lost_target_frac","box_wall":"lost_walls_frac"})
def add_err(df, tags):
    """binomial 1-sigma errors; band sizes taken from the trapping_vs_r0 bins of each run"""
    bands = {"axis_0_8mm": (0,8), "core_8_48mm": (8,48), "edge_48_52mm": (48,52)}
    cols = {k: [] for k in ["n_total"]+["n_"+b for b in bands]}
    for t in tags:
        d = pd.read_csv(t+"_analysis/trapping_vs_r0.csv")
        cols["n_total"].append(int(d.n.sum()))
        for b,(a,z) in bands.items():
            cols["n_"+b].append(int(d.n[(d.r0_min_mm>=a-1e-9)&(d.r0_max_mm<=z+1e-9)].sum()))
    out = df.copy()
    for k,v in cols.items(): out[k] = v
    se = lambda f,n: np.sqrt(f*(1-f)/n)
    out["err_1200ns_frac"] = se(out.trapped_1200ns_frac, out.n_total).round(5)
    out["err_100ns_frac"] = se(out.trapped_100ns_frac, out.n_total).round(5)
    for b in bands:
        out[f"err_{b}_frac"] = se(out[f"trapped_{b}_frac"], out[f"n_{b}"]).round(5)
    first = [c for c in out.columns if not c.startswith(("err_","n_"))]
    order = []
    for c in first:
        order.append(c)
        e = {"trapped_1200ns_frac":"err_1200ns_frac","trapped_100ns_frac":"err_100ns_frac"}.get(c)
        for b in bands:
            if c == f"trapped_{b}_frac": e = f"err_{b}_frac"
        if e: order.append(e)
    return out[order + [c for c in out.columns if c.startswith("n_")]]
c2s = add_err(c2s, [f"ensemble_500g_2000e_v31_c2m{-int(v)}" for v in c2s.C2_At])
for k in ["trapped_1200ns","lost_target","lost_walls"]:
    col = k+"_frac" if k!="trapped_1200ns" else "trapped_1200ns_frac"
    c2s[k+"_count"] = (c2s[col]*c2s.n_total).round().astype(int)
    c2s[k+"_count_err"] = np.sqrt(c2s[k+"_count"]).round(1)
c2s["lost_total_count"] = c2s.lost_target_count + c2s.lost_walls_count
c2s["lost_total_count_err"] = np.sqrt(c2s.lost_total_count).round(1)
sheets["C2_sweep_fine"] = ("Fine C2 sweep (C1 +3000 At, 2000 electrons/run). Field numbers from FEMM + trapping fractions (0-1) by launch band. err_* = binomial 1-sigma statistical error sqrt(f(1-f)/n), n = electrons in that band (n_* columns).", c2s)
c1s = pd.read_csv("v31_c1_sweep_summary.csv")
c1s = c1s.rename(columns={"surv_100ns":"trapped_100ns_frac","surv_end":"trapped_1200ns_frac","err_end":"stat_err_frac","edge_48_52mm":"trapped_edge_48_52mm_frac",
     "core_8_48mm":"trapped_core_8_48mm_frac","axis_0_8mm":"trapped_axis_0_8mm_frac","target_face":"lost_target_frac","box_wall":"lost_walls_frac",
     "P_C1_W":"coil_power_C1_W_est","P_C2_W":"coil_power_C2_W_est","P_total_W":"coil_power_total_W_est","rgyro_400eV_mm":"gyroradius_400eV_mm"})
sheets["C1_sweep"] = ("C1 sweep with C2 = -0.483*C1 (2000 electrons/run). Coil power is a scaled estimate.", c1s)

d0 = pd.read_csv("ensemble_500g_2000e_v31_c2m1450_analysis/trapping_vs_r0.csv")
tv = pd.DataFrame({"r0_min_mm": d0.r0_min_mm, "r0_max_mm": d0.r0_max_mm, "r0_mid_mm": (d0.r0_min_mm+d0.r0_max_mm)/2})
for k,v in wide.items():
    if len(v)==len(tv): tv[k+" [%]"] = np.round(v,2)
sheets["Trapping_vs_launch_r"] = ("Trapped % by launch radius r0 (4 mm bins), one column per run.", tv)

L = []
for lab, tag in [("no shield","ensemble_500g_2000e_v31_c2m1450"),("with shield","ensemble_500g_2000e_v31_c2m1450_shield")]:
    l = pd.read_csv(tag+"_analysis/losses.csv"); l.insert(0,"case",lab); L.append(l)
sheets["Losses_final"] = ("Every lost electron in the final-config trapping run: where/when it was lost, launch radius and energy. Walls are not position-recorded.", pd.concat(L, ignore_index=True))

# ---- 5. MCC
mj = json.load(open("mcc_800ns_200e_v31_c2m1450_analysis/mcc_summary.json"))
ms = pd.DataFrame([(k, v) for k,v in mj.items()], columns=["quantity","value"])
ms.loc[len(ms)] = ["energy_per_ion_pair_eV (report)", 29.4]
ms.loc[len(ms)] = ["Ar reference W value eV", 26.4]
sheets["MCC_summary"] = ("Trapping with Ar collisions, 0.5 Pa, 200 primaries, 800 ns, final config.", ms)
mr = pd.read_csv("mcc_800ns_200e_v31_c2m1450_analysis/ionization_radial.csv")
mr.insert(2, "r_mid_mm", (mr.r_min_mm+mr.r_max_mm)/2)
mr["share_pct"] = mr.ions_z_below_10mm/mr.ions_z_below_10mm.sum()*100
sheets["MCC_ionization_radial"] = ("Radial distribution of ionization events (ions born at z < 10 mm), 2 mm bins. This is the predicted erosion-groove shape.", mr.round(5))

# ---- 6. Shield
sh = pd.DataFrame([
 ["Collisionless 1200 ns","trapped %",94.10,94.10],["Collisionless 1200 ns","lost to target %",3.65,3.65],
 ["Collisionless 1200 ns","lost to walls %",2.25,2.25],["Collisionless 1200 ns","electrons on shield","-",0],
 ["MCC 400 ns","ionizations per primary",12.87,12.73],["MCC 400 ns","electrons in volume",2735,2696],
 ["MCC 400 ns","electrons / ions on shield","-","1 / 0"]], columns=["test","quantity","no_shield","with_shield"])
sheets["Shield_stageA"] = ("Grounded shield ring (r >= 60 mm, z 4-11 mm) vs no shield, final config.", sh)

# ---- 7. RZ self-consistent
O = "rzpic_10us_v31_c2m1450_shield_output/"
c = pd.read_csv(O+"circuit.csv").drop_duplicates("step", keep="last").sort_values("step")
c = c.rename(columns={"V_target":"V_cathode_V","I_inst_mA":"I_instant_mA","I_filt_mA":"I_filtered_mA"})
c["P_W"] = c.V_cathode_V*c.I_filtered_mA/1e3
cn = np.loadtxt(O+"counts.txt")
cn = pd.DataFrame({"step": cn[:,0].astype(int), "e_physical": cn[:,6], "ion_physical": cn[:,7]})
c = c.merge(cn, on="step", how="left")
sheets["RZ_circuit_timeseries"] = ("Self-consistent RZ run, every 20 ns: cathode voltage, current (instant and 200 ns filtered), power, macro- and physical particle counts, emitted secondaries. Supply 600 V / 8 kOhm ballast.", c)

z = np.load(O+"erosion.npz")
re_ = z["r_edges_m"]*1e3; area = np.pi*(re_[1:]**2-re_[:-1]**2)*1e-6
t_end = c.t_us.max()*1e-6
er = pd.DataFrame({"r_min_mm": re_[:-1], "r_max_mm": re_[1:], "r_mid_mm": (re_[1:]+re_[:-1])/2,
   "ions_cumulative": z["ions"], "ion_energy_cumulative_eV": z["energy_eV"]})
er["mean_ion_energy_eV"] = np.where(er.ions_cumulative>0, er.ion_energy_cumulative_eV/er.ions_cumulative, np.nan)
er["ions_per_m2_cumulative"] = er.ions_cumulative/area
er["share_pct"] = er.ions_cumulative/er.ions_cumulative.sum()*100
sheets["RZ_erosion_profile"] = (f"Ion impacts on the target face, 1 mm radial bins, summed from t=0 to {c.t_us.max():.2f} us (physical ions). Erosion depth scales with ions x sputter yield(E).", er)

def load_fields(fn):
    h = h5py.File(fn); it = list(h["data"].keys())[0]; m = h[f"data/{it}/fields"]
    t = h[f"data/{it}"].attrs["time"]*1e6
    phi = m["phi"][0]; ne = -m["rho_electrons"][0]/E_CH; ni = m["rho_ions"][0]/E_CH
    nz, nr = phi.shape; dz, dr = m["phi"].attrs["gridSpacing"]
    zc = (np.arange(nz)+0.5)*dz*1e3; rc = (np.arange(nr)+0.5)*dr*1e3
    return t, zc, rc, phi, ne, ni
t, zc, rc, phi, ne, ni = load_fields(O+"fields/openpmd_150000.h5")
R, Z = np.meshgrid(rc, zc)
fmap = pd.DataFrame({"r_mm": R.ravel(), "z_mm": Z.ravel(), "phi_V": phi.ravel(), "n_e_m3": ne.ravel(), "n_i_m3": ni.ravel()})
sheets["RZ_fields_3us_map"] = (f"Potential and electron/ion density maps at t = {t:.2f} us, 0.4 mm cell centres, long format (pivot r_mm x z_mm for heatmaps). Target at z=0.", fmap)

prof_r, prof_z, peaks = {"r_mm": rc}, {"z_mm": zc}, []
ir31 = np.argmin(abs(rc-31))
for fn in sorted(glob.glob(O+"fields/openpmd_*.h5")):
    t, zc, rc, phi, ne, ni = load_fields(fn)
    iz = np.unravel_index(np.argmax(ne), ne.shape)
    prof_r[f"n_e t={t:.1f}us [m-3]"] = ne[:int(round(5/0.4))].mean(axis=0)  # z 0-5 mm average
    prof_z[f"n_e t={t:.1f}us [m-3]"] = ne[:, ir31]
    prof_z[f"phi t={t:.1f}us [V]"] = phi[:, ir31]
    peaks.append({"t_us": round(t,2), "n_e_peak_m3": ne.max(), "r_at_peak_mm": rc[iz[1]], "z_at_peak_mm": zc[iz[0]],
                  "n_i_peak_m3": ni.max(), "phi_min_V": phi.min(), "phi_max_V": phi.max()})
sheets["RZ_density_peaks"] = ("Peak electron/ion density, its location, and potential range at each saved field time.", pd.DataFrame(peaks))
sheets["RZ_radial_profiles"] = ("Electron density vs r, averaged over z = 0-5 mm above the target, for each saved time.", pd.DataFrame(prof_r))
sheets["RZ_axial_profiles"] = ("Electron density and potential vs height z at r = 31 mm (racetrack), each saved time. Shows the sheath and plasma.", pd.DataFrame(prof_z))

# ---- README + write
readme = pd.DataFrame([(k, v[0], len(v[1])) for k,v in sheets.items()], columns=["sheet","contents","rows"])
with pd.ExcelWriter(OUT+"Magnetron_V31_simulation_data.xlsx", engine="openpyxl") as xw:
    hdr = pd.DataFrame({"Magnetron V3.1 simulation data export": [
        "Units are in column names. Fractions are 0-1, percentages say pct or %.",
        "Final config: C1 = +3000 At, C2 = -1450 At, Cu target D100 mm, Ar 0.5 Pa.",
        "RZ run is in progress: data up to t = %.2f us." % c.t_us.max(), ""]})
    hdr.to_excel(xw, "README", index=False)
    readme.to_excel(xw, "README", index=False, startrow=6)
    for k,(desc,df) in sheets.items():
        pd.DataFrame({desc: []}).to_excel(xw, k, index=False)
        df.to_excel(xw, k, index=False, startrow=2)
        df.to_csv(OUT+k+".csv", index=False)
    for ws in xw.book.worksheets:
        ws["A1"].font = Font(bold=True, italic=ws.title!="README", size=12 if ws.title=="README" else 10)
        hrow = 7 if ws.title=="README" else 3
        for cell in ws[hrow]:
            cell.font = Font(bold=True, color="FFFFFF"); cell.fill = PatternFill("solid", fgColor="1F4E79")
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.freeze_panes = ws.cell(row=hrow+1, column=1)
        for i, col in enumerate(ws.iter_cols(min_row=hrow, max_row=min(ws.max_row, hrow+200)), 1):
            w = max(len(str(x.value)) if x.value is not None else 0 for x in col)
            ws.column_dimensions[get_column_letter(i)].width = min(max(10, w+2), 22)
    xw.book["README"].column_dimensions["B"].width = 110
print(readme.to_string())
