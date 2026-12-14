-- ============================================================================
--  Magnetron V3.1 from the Fusion cross-section (Sketch1.dxf, YZ plane)
--  FEMM 4.2 Lua script (Lua 4).  Run: File > Open Lua Script
--
--  Geometry: your Fusion sketch, right half (r >= 0), cleaned: crossing
--  polylines split at the axis, collinear overlaps split, duplicates removed
--  (234 segments).  Coordinates are the Fusion/assembly coordinates:
--     r = sketch X,  z = sketch Y,  mm.   Target front face at z = 52 mm,
--     plasma side z > 52.
--  Every part has its own region and material. Aluminium, copper, G10 are
--  mu_r = 1 (magnetostatics: they act like air) - they are here so the model
--  is your real geometry. Only the pole is magnetic.
--
--  The YZ cut crosses the 6 mm water slot, so the slot appears as a 3 mm
--  radius hole on the axis (z 0..44). That is your geometry as cut, not an
--  equivalent value.
--
--  Coils: 1 turn carrying the ampere-turns (same field as N turns at NI/N).
--     C1 +3000 At (500 t x 6.000 A),  C2 -1800 At (377 t x 4.775 A), 1.00 mm wire
--
--  Outputs (FEMM working folder):
--     <OUTNAME>_summary.txt
--     <OUTNAME>_line_z1.csv   line 1 mm above target face (assembly z = 53),
--                             same columns as the Maxwell export
--     <OUTNAME>_grid.fld      x y z Bx By Bz, z measured FROM THE TARGET FACE
--                             -> ansys_fld_to_openpmd.py --geometry rz
-- ============================================================================

NI1, NI2 = 3000, -1800
OUTNAME  = "magnetron_v31_fusion_ext"
ZT       = 52            -- target front face (assembly z)

-- materials of the non-magnetic parts (all mu_r = 1; change names if you like)
STEEL   = "1010 Steel"          -- pole (Maxwell: steel_1008)
COPPER  = "Copper"
AL      = "Aluminium 6061"
G10     = "G10"
AIR     = "Air"
BODY, COOLER1, COOLER2, BAYONET, TARGET, INSUL = AL, COPPER, AL, AL, COPPER, G10

-- mesh sizes (mm)
MP, MS, MT, AUTO = 0.35, 0.8, 0.5, 0

-- export grid, z relative to target face (must be uniform for WarpX)
GR0, GR1, GDR = 0, 110, 0.25
GZ0, GZ1, GDZ = 0, 100, 0.25

newdocument(0)
mi_probdef(0, "millimeters", "axi", 1e-8, 0, 30)
mi_getmaterial("Air")
mi_getmaterial(STEEL)
mi_getmaterial("Copper")
mi_addmaterial(AL,  1, 1, 0, 0, 24.6, 0, 0, 1, 0, 0, 0, 0, 0)
mi_addmaterial(G10, 1, 1, 0, 0, 0,    0, 0, 1, 0, 0, 0, 0, 0)
mi_addcircprop("C1", NI1, 1)
mi_addcircprop("C2", NI2, 1)

function label(x, y, mat, mesh, circ)
  local turns = 0
  if circ ~= "<None>" then turns = 1 end
  mi_addblocklabel(x, y)
  mi_selectlabel(x, y)
  if mesh > 0 then
    mi_setblockprop(mat, 0, mesh, circ, 0, 0, turns)
  else
    mi_setblockprop(mat, 1, 0, circ, 0, 0, turns)
  end
  mi_clearselected()
end

-- ---------------- geometry from Sketch1.dxf + plasma/source boxes + axis ----
mi_drawline(0.0000, -240.0000, 0.0000, -15.0000)
mi_drawline(0.0000, -15.0000, 0.0000, 0.0000)
mi_drawline(0.0000, -15.0000, 130.0000, -15.0000)
mi_drawline(0.0000, 0.0000, 0.0000, 44.0000)
mi_drawline(0.0000, 44.0000, 0.0000, 49.0000)
mi_drawline(0.0000, 44.0000, 3.0000, 44.0000)
mi_drawline(0.0000, 49.0000, 0.0000, 52.0000)
mi_drawline(0.0000, 49.0000, 50.0000, 49.0000)
mi_drawline(0.0000, 52.0000, 0.0000, 154.0000)
mi_drawline(0.0000, 52.0000, 50.0000, 52.0000)
mi_drawline(0.0000, 154.0000, 0.0000, 360.0000)
mi_drawline(0.0000, 154.0000, 112.0000, 154.0000)
mi_drawline(3.0000, 0.0000, 3.0000, 4.0000)
mi_drawline(3.0000, 0.0000, 54.0000, 0.0000)
mi_drawline(3.0000, 4.0000, 3.0000, 44.0000)
mi_drawline(3.0000, 4.0000, 50.0000, 4.0000)
mi_drawline(3.0000, 44.0000, 16.0000, 44.0000)
mi_drawline(16.0000, 14.0000, 16.0000, 44.0000)
mi_drawline(16.0000, 14.0000, 40.0000, 14.0000)
mi_drawline(16.0000, 44.0000, 40.0000, 44.0000)
mi_drawline(17.0000, 15.0000, 17.0000, 43.0000)
mi_drawline(17.0000, 15.0000, 39.0000, 15.0000)
mi_drawline(17.0000, 43.0000, 39.0000, 43.0000)
mi_drawline(39.0000, 15.0000, 39.0000, 43.0000)
mi_drawline(40.0000, 14.0000, 40.0000, 44.0000)
mi_drawline(40.0000, 44.0000, 50.0000, 44.0000)
mi_drawline(50.0000, 4.0000, 50.0000, 44.0000)
mi_drawline(50.0000, 44.0000, 54.5000, 44.0000)
mi_drawline(50.0000, 49.0000, 50.0000, 51.5000)
mi_drawline(50.0000, 49.0000, 60.0000, 49.0000)
mi_drawline(50.0000, 51.5000, 50.0000, 52.0000)
mi_drawline(50.0000, 51.5000, 60.0000, 51.5000)
mi_drawline(50.0000, 52.0000, 112.0000, 52.0000)
mi_drawline(54.0000, 0.0000, 54.0000, 5.0000)
mi_drawline(54.0000, 0.0000, 71.0000, 0.0000)
mi_drawline(54.0000, 5.0000, 54.0000, 39.0000)
mi_drawline(54.0000, 5.0000, 71.0000, 5.0000)
mi_drawline(54.0000, 39.0000, 71.0000, 39.0000)
mi_drawline(54.5000, 43.0000, 54.5000, 44.0000)
mi_drawline(54.5000, 43.0000, 55.5000, 43.0000)
mi_drawline(54.5000, 44.0000, 55.5000, 44.0000)
mi_drawline(55.0000, 6.0000, 55.0000, 38.0000)
mi_drawline(55.0000, 6.0000, 70.0000, 6.0000)
mi_drawline(55.0000, 38.0000, 70.0000, 38.0000)
mi_drawline(55.5000, 43.0000, 55.5000, 44.0000)
mi_drawline(55.5000, 44.0000, 60.0000, 44.0000)
mi_drawline(60.0000, 44.0000, 60.0000, 49.0000)
mi_drawline(60.0000, 44.0000, 75.0000, 44.0000)
mi_drawline(60.0000, 49.0000, 60.0000, 51.5000)
mi_drawline(60.0000, 51.5000, 67.5000, 51.5000)
mi_drawline(67.5000, 49.0000, 67.5000, 51.5000)
mi_drawline(67.5000, 49.0000, 75.0000, 49.0000)
mi_drawline(70.0000, 6.0000, 70.0000, 38.0000)
mi_drawline(71.0000, 0.0000, 71.0000, 5.0000)
mi_drawline(71.0000, 0.0000, 75.0000, 0.0000)
mi_drawline(71.0000, 5.0000, 71.0000, 39.0000)
mi_drawline(74.9265, 24.4584, 74.9265, 24.5416)
mi_drawline(74.9265, 24.4584, 75.4825, 24.1374)
mi_drawline(74.9265, 24.5416, 75.4825, 24.8626)
mi_drawline(74.9265, 25.4584, 74.9265, 25.5416)
mi_drawline(74.9265, 25.4584, 75.4825, 25.1374)
mi_drawline(74.9265, 25.5416, 75.4825, 25.8626)
mi_drawline(74.9265, 26.4584, 74.9265, 26.5416)
mi_drawline(74.9265, 26.4584, 75.4825, 26.1374)
mi_drawline(74.9265, 26.5416, 75.4825, 26.8626)
mi_drawline(74.9265, 27.4584, 74.9265, 27.5416)
mi_drawline(74.9265, 27.4584, 75.4825, 27.1374)
mi_drawline(74.9265, 27.5416, 75.4825, 27.8626)
mi_drawline(74.9265, 28.4584, 74.9265, 28.5416)
mi_drawline(74.9265, 28.4584, 75.4825, 28.1374)
mi_drawline(74.9265, 28.5416, 75.4825, 28.8626)
mi_drawline(74.9265, 29.4584, 74.9265, 29.5416)
mi_drawline(74.9265, 29.4584, 75.4825, 29.1374)
mi_drawline(74.9265, 29.5416, 75.4825, 29.8626)
mi_drawline(74.9265, 30.4584, 74.9265, 30.5416)
mi_drawline(74.9265, 30.4584, 75.4825, 30.1374)
mi_drawline(74.9265, 30.5416, 75.4825, 30.8626)
mi_drawline(74.9265, 31.4584, 74.9265, 31.5416)
mi_drawline(74.9265, 31.4584, 75.4825, 31.1374)
mi_drawline(74.9265, 31.5416, 75.4825, 31.8626)
mi_drawline(74.9265, 32.4584, 74.9265, 32.5416)
mi_drawline(74.9265, 32.4584, 75.4825, 32.1374)
mi_drawline(74.9265, 32.5416, 75.4825, 32.8626)
mi_drawline(74.9265, 33.4584, 74.9265, 33.5416)
mi_drawline(74.9265, 33.4584, 75.4825, 33.1374)
mi_drawline(74.9265, 33.5416, 75.4825, 33.8626)
mi_drawline(74.9265, 34.4584, 74.9265, 34.5416)
mi_drawline(74.9265, 34.4584, 75.4825, 34.1374)
mi_drawline(74.9265, 34.5416, 75.4825, 34.8626)
mi_drawline(74.9265, 35.4584, 74.9265, 35.5416)
mi_drawline(74.9265, 35.4584, 75.4825, 35.1374)
mi_drawline(74.9265, 35.5416, 75.4825, 35.8626)
mi_drawline(74.9265, 36.4584, 74.9265, 36.5416)
mi_drawline(74.9265, 36.4584, 75.4825, 36.1374)
mi_drawline(74.9265, 36.5416, 75.4825, 36.8626)
mi_drawline(74.9265, 37.4584, 74.9265, 37.5416)
mi_drawline(74.9265, 37.4584, 75.4825, 37.1374)
mi_drawline(74.9265, 37.5416, 75.4825, 37.8626)
mi_drawline(74.9265, 38.4584, 74.9265, 38.5416)
mi_drawline(74.9265, 38.4584, 75.4825, 38.1374)
mi_drawline(74.9265, 38.5416, 75.4825, 38.8626)
mi_drawline(74.9265, 39.4584, 74.9265, 39.5416)
mi_drawline(74.9265, 39.4584, 75.4825, 39.1374)
mi_drawline(74.9265, 39.5416, 75.4825, 39.8626)
mi_drawline(74.9265, 40.4584, 74.9265, 40.5416)
mi_drawline(74.9265, 40.4584, 75.4825, 40.1374)
mi_drawline(74.9265, 40.5416, 75.4825, 40.8626)
mi_drawline(74.9265, 41.4584, 74.9265, 41.5416)
mi_drawline(74.9265, 41.4584, 75.4825, 41.1374)
mi_drawline(74.9265, 41.5416, 75.4825, 41.8626)
mi_drawline(74.9265, 42.4584, 74.9265, 42.5416)
mi_drawline(74.9265, 42.4584, 75.4825, 42.1374)
mi_drawline(74.9265, 42.5416, 75.4825, 42.8626)
mi_drawline(74.9265, 43.4584, 74.9265, 43.5416)
mi_drawline(74.9265, 43.4584, 75.4825, 43.1374)
mi_drawline(74.9265, 43.5416, 75.4825, 43.8626)
mi_drawline(75.0000, 0.0000, 75.0000, 11.5000)
mi_drawline(75.0000, 11.5000, 100.0000, 11.5000)
mi_drawline(75.0000, 44.0000, 75.0000, 49.0000)
mi_drawline(75.0000, 44.0000, 75.4825, 44.0000)
mi_drawline(75.4825, 24.0000, 75.4825, 24.1374)
mi_drawline(75.4825, 24.0000, 81.0735, 24.0000)
mi_drawline(75.4825, 24.8626, 75.4825, 25.1374)
mi_drawline(75.4825, 25.8626, 75.4825, 26.1374)
mi_drawline(75.4825, 26.8626, 75.4825, 27.1374)
mi_drawline(75.4825, 27.8626, 75.4825, 28.1374)
mi_drawline(75.4825, 28.8626, 75.4825, 29.1374)
mi_drawline(75.4825, 29.8626, 75.4825, 30.1374)
mi_drawline(75.4825, 30.8626, 75.4825, 31.1374)
mi_drawline(75.4825, 31.8626, 75.4825, 32.1374)
mi_drawline(75.4825, 32.8626, 75.4825, 33.1374)
mi_drawline(75.4825, 33.8626, 75.4825, 34.1374)
mi_drawline(75.4825, 34.8626, 75.4825, 35.1374)
mi_drawline(75.4825, 35.8626, 75.4825, 36.1374)
mi_drawline(75.4825, 36.8626, 75.4825, 37.1374)
mi_drawline(75.4825, 37.8626, 75.4825, 38.1374)
mi_drawline(75.4825, 38.8626, 75.4825, 39.1374)
mi_drawline(75.4825, 39.8626, 75.4825, 40.1374)
mi_drawline(75.4825, 40.8626, 75.4825, 41.1374)
mi_drawline(75.4825, 41.8626, 75.4825, 42.1374)
mi_drawline(75.4825, 42.8626, 75.4825, 43.1374)
mi_drawline(75.4825, 43.8626, 75.4825, 44.0000)
mi_drawline(80.5175, 24.3626, 80.5175, 24.6374)
mi_drawline(80.5175, 24.3626, 81.0735, 24.0416)
mi_drawline(80.5175, 24.6374, 81.0735, 24.9584)
mi_drawline(80.5175, 25.3626, 80.5175, 25.6374)
mi_drawline(80.5175, 25.3626, 81.0735, 25.0416)
mi_drawline(80.5175, 25.6374, 81.0735, 25.9584)
mi_drawline(80.5175, 26.3626, 80.5175, 26.6374)
mi_drawline(80.5175, 26.3626, 81.0735, 26.0416)
mi_drawline(80.5175, 26.6374, 81.0735, 26.9584)
mi_drawline(80.5175, 27.3626, 80.5175, 27.6374)
mi_drawline(80.5175, 27.3626, 81.0735, 27.0416)
mi_drawline(80.5175, 27.6374, 81.0735, 27.9584)
mi_drawline(80.5175, 28.3626, 80.5175, 28.6374)
mi_drawline(80.5175, 28.3626, 81.0735, 28.0416)
mi_drawline(80.5175, 28.6374, 81.0735, 28.9584)
mi_drawline(80.5175, 29.3626, 80.5175, 29.6374)
mi_drawline(80.5175, 29.3626, 81.0735, 29.0416)
mi_drawline(80.5175, 29.6374, 81.0735, 29.9584)
mi_drawline(80.5175, 30.3626, 80.5175, 30.6374)
mi_drawline(80.5175, 30.3626, 81.0735, 30.0416)
mi_drawline(80.5175, 30.6374, 81.0735, 30.9584)
mi_drawline(80.5175, 31.3626, 80.5175, 31.6374)
mi_drawline(80.5175, 31.3626, 81.0735, 31.0416)
mi_drawline(80.5175, 31.6374, 81.0735, 31.9584)
mi_drawline(80.5175, 32.3626, 80.5175, 32.6374)
mi_drawline(80.5175, 32.3626, 81.0735, 32.0416)
mi_drawline(80.5175, 32.6374, 81.0735, 32.9584)
mi_drawline(80.5175, 33.3626, 80.5175, 33.6374)
mi_drawline(80.5175, 33.3626, 81.0735, 33.0416)
mi_drawline(80.5175, 33.6374, 81.0735, 33.9584)
mi_drawline(80.5175, 34.3626, 80.5175, 34.6374)
mi_drawline(80.5175, 34.3626, 81.0735, 34.0416)
mi_drawline(80.5175, 34.6374, 81.0735, 34.9584)
mi_drawline(80.5175, 35.3626, 80.5175, 35.6374)
mi_drawline(80.5175, 35.3626, 81.0735, 35.0416)
mi_drawline(80.5175, 35.6374, 81.0735, 35.9584)
mi_drawline(80.5175, 36.3626, 80.5175, 36.6374)
mi_drawline(80.5175, 36.3626, 81.0735, 36.0416)
mi_drawline(80.5175, 36.6374, 81.0735, 36.9584)
mi_drawline(80.5175, 37.3626, 80.5175, 37.6374)
mi_drawline(80.5175, 37.3626, 81.0735, 37.0416)
mi_drawline(80.5175, 37.6374, 81.0735, 37.9584)
mi_drawline(80.5175, 38.3626, 80.5175, 38.6374)
mi_drawline(80.5175, 38.3626, 81.0735, 38.0416)
mi_drawline(80.5175, 38.6374, 81.0735, 38.9584)
mi_drawline(80.5175, 39.3626, 80.5175, 39.6374)
mi_drawline(80.5175, 39.3626, 81.0735, 39.0416)
mi_drawline(80.5175, 39.6374, 81.0735, 39.9584)
mi_drawline(80.5175, 40.3626, 80.5175, 40.6374)
mi_drawline(80.5175, 40.3626, 81.0735, 40.0416)
mi_drawline(80.5175, 40.6374, 81.0735, 40.9584)
mi_drawline(80.5175, 41.3626, 80.5175, 41.6374)
mi_drawline(80.5175, 41.3626, 81.0735, 41.0416)
mi_drawline(80.5175, 41.6374, 81.0735, 41.9584)
mi_drawline(80.5175, 42.3626, 80.5175, 42.6374)
mi_drawline(80.5175, 42.3626, 81.0735, 42.0416)
mi_drawline(80.5175, 42.6374, 81.0735, 42.9584)
mi_drawline(80.5175, 43.3626, 80.5175, 43.6374)
mi_drawline(80.5175, 43.3626, 81.0735, 43.0416)
mi_drawline(80.5175, 43.6374, 81.0735, 43.9584)
mi_drawline(81.0000, 44.0000, 81.0000, 49.0000)
mi_drawline(81.0000, 44.0000, 81.0735, 44.0000)
mi_drawline(81.0000, 49.0000, 85.0000, 49.0000)
mi_drawline(81.0735, 24.0000, 81.0735, 24.0416)
mi_drawline(81.0735, 24.9584, 81.0735, 25.0416)
mi_drawline(81.0735, 25.9584, 81.0735, 26.0416)
mi_drawline(81.0735, 26.9584, 81.0735, 27.0416)
mi_drawline(81.0735, 27.9584, 81.0735, 28.0416)
mi_drawline(81.0735, 28.9584, 81.0735, 29.0416)
mi_drawline(81.0735, 29.9584, 81.0735, 30.0416)
mi_drawline(81.0735, 30.9584, 81.0735, 31.0416)
mi_drawline(81.0735, 31.9584, 81.0735, 32.0416)
mi_drawline(81.0735, 32.9584, 81.0735, 33.0416)
mi_drawline(81.0735, 33.9584, 81.0735, 34.0416)
mi_drawline(81.0735, 34.9584, 81.0735, 35.0416)
mi_drawline(81.0735, 35.9584, 81.0735, 36.0416)
mi_drawline(81.0735, 36.9584, 81.0735, 37.0416)
mi_drawline(81.0735, 37.9584, 81.0735, 38.0416)
mi_drawline(81.0735, 38.9584, 81.0735, 39.0416)
mi_drawline(81.0735, 39.9584, 81.0735, 40.0416)
mi_drawline(81.0735, 40.9584, 81.0735, 41.0416)
mi_drawline(81.0735, 41.9584, 81.0735, 42.0416)
mi_drawline(81.0735, 42.9584, 81.0735, 43.0416)
mi_drawline(81.0735, 43.9584, 81.0735, 44.0000)
mi_drawline(81.0735, 44.0000, 85.0000, 44.0000)
mi_drawline(85.0000, 21.5000, 85.0000, 44.0000)
mi_drawline(85.0000, 21.5000, 100.0000, 21.5000)
mi_drawline(85.0000, 44.0000, 85.0000, 49.0000)
mi_drawline(100.0000, 11.5000, 100.0000, 21.5000)
mi_drawline(112.0000, 52.0000, 112.0000, 154.0000)
mi_drawline(112.0000, 52.0000, 130.0000, 52.0000)
mi_drawline(130.0000, -15.0000, 130.0000, 52.0000)

-- ---------------- regions ---------------------------------------------------
label(30.000, 9.000, STEEL, MS, "<None>")   -- Pole (steel_1008)
label(28.000, 29.000, COPPER, MS, "C1")   -- C1 coil
label(16.500, 29.000, INSUL, MS, "<None>")   -- C1 insulation (G10)
label(62.500, 22.000, COPPER, MS, "C2")   -- C2 coil
label(54.500, 22.000, INSUL, MS, "<None>")   -- C2 insulation (G10)
label(62.500, 2.500, COOLER2, MS, "<None>")   -- Secondary coil cooler
label(52.000, 20.000, BODY, MS, "<None>")   -- Magnetron body (aluminium)
label(55.000, 43.500, AIR, MS, "<None>")   -- O-ring groove (air)
label(30.000, 46.500, COOLER1, MS, "<None>")   -- Target cooler
label(25.000, 50.500, TARGET, MT, "<None>")   -- Target (copper)
label(55.000, 50.200, TARGET, MT, "<None>")   -- Target lug (copper)
label(70.000, 46.500, BAYONET, MS, "<None>")   -- Bayonet / clamp ring
label(83.000, 46.500, BAYONET, MS, "<None>")   -- Bayonet outer rim
label(37.500, 92.000, AIR, MP, "<None>")   -- Plasma region (vacuum)
label(105.000, 30.000, AIR, MS, "<None>")   -- Source region (air)
label(200.000, 60.000, AIR, AUTO, "<None>")   -- Far field (air)

mi_makeABC(7, 300, 0, 60, 0)
mi_zoomnatural()
mi_saveas(OUTNAME .. ".fem")
mi_analyze(1)
mi_loadsolution()
mo_seteditmode("point")

-- ---------------- post-processing ------------------------------------------
function getb(r, z)
  local a, br, bz
  if r < 1e-3 then
    a, br, bz = mo_getpointvalues(1e-3, z); br = 0
  else
    a, br, bz = mo_getpointvalues(r, z)
  end
  return br, bz
end
function geta(r, z)
  local a = mo_getpointvalues(r, z)
  return a
end
function in_steel(r, z)       -- pole: r 3..50, z 4..44 minus coil cavity r16..40 z14..44
  if r < 3 or r > 50 or z < 4 or z > 44 then return nil end
  if z > 14 and r > 16 and r < 40 then return nil end
  return 1
end

ZL = ZT + 1
fl = openfile(OUTNAME .. "_line_z1.csv", "w")
write(fl, "\"Distance [mm]\",\"Bx []\",\"Bz []\"\n")
r = 0
prev = nil; r_race = -1; bt_race = 0; psimax = 0; psiR = 0; btmax = 0; r_btmax = 0
while r <= 70.0001 do
  br, bz = getb(r, ZL)
  write(fl, format("%.2f,%.8e,%.8e\n", r, br, bz))
  if r > 0 and r <= 50 then
    psi = r * geta(r, ZL)
    if abs(psi) > abs(psimax) then psimax = psi end
    psiR = psi
    if abs(br) > btmax then btmax = abs(br); r_btmax = r end
    if prev and r_race < 0 and prev * bz < 0 then r_race = r; bt_race = abs(br) end
  end
  if r > 0 then prev = bz end
  r = r + 0.07
end
closefile(fl)
retfrac = 0
if psimax ~= 0 then retfrac = (psimax - psiR) / psimax end

tmp, bz0 = getb(0, ZL)
znull = -1
z = ZL
while z <= ZT + 200 do
  tmp, b2 = getb(0, z)
  if b2 * bz0 < 0 then znull = z - ZT; z = 1e6 end
  z = z + 0.25
end

bmax = 0
rr = 3.25
while rr < 50 do
  zz = 4.25
  while zz < 44 do
    if in_steel(rr, zz) then
      b1, b2 = getb(rr, zz)
      b = sqrt(b1 * b1 + b2 * b2)
      if b > bmax then bmax = b end
    end
    zz = zz + 0.5
  end
  rr = rr + 0.5
end

fs = openfile(OUTNAME .. "_summary.txt", "w")
s = format("Magnetron V3.1 (Fusion section) FEMM  C1=%d At  C2=%d At\n" ..
  "racetrack (Bz=0, 1 mm above target): r = %.2f mm, B_parallel = %.1f mT\n" ..
  "max B_parallel on target: %.1f mT at r = %.1f mm\n" ..
  "flux return within r = 50 mm: %.3f\n" ..
  "axis null (distance from target face): %s mm\n" ..
  "max |B| in steel: %.2f T\n",
  NI1, NI2, r_race, bt_race * 1000, btmax * 1000, r_btmax, retfrac,
  (znull > 0 and format("%.2f", znull)) or "none", bmax)
write(fs, s); closefile(fs); print(s)

fg = openfile(OUTNAME .. "_grid.fld", "w")
write(fg, format("%% FEMM 4.2 magnetron V3.1 (Fusion section), C1=%d At C2=%d At\n", NI1, NI2))
write(fg, format("%% length unit: 1mm, z from target face, grid dr %.3fmm dz %.3fmm, B in tesla\n", GDR, GDZ))
write(fg, "% x y z Bx By Bz\n")
nr = floor((GR1 - GR0) / GDR + 0.5)
nz = floor((GZ1 - GZ0) / GDZ + 0.5)
for i = 0, nr do
  r = GR0 + i * GDR
  for k = 0, nz do
    z = GZ0 + k * GDZ
    br, bz = getb(r, ZT + z)
    write(fg, format("%.4f 0 %.4f %.8e 0 %.8e\n", r, z, br, bz))
  end
end
closefile(fg)
print("grid written: " .. (nr + 1) .. " x " .. (nz + 1) .. " points")
mo_showdensityplot(1, 0, 0.1, 0, "bmag")

-- headless run: mark completion, then close FEMM
fd = openfile(OUTNAME .. "_done.txt", "w"); write(fd, "done\n"); closefile(fd)
quit()
