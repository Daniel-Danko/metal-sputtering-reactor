import sys
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.TopLoc import TopLoc_Location
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetNameMode(True)
r.ReadFile(sys.argv[1]); r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
def name(l):
    a = TDataStd_Name()
    return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else "?"
rows = []
def walk(l, loc, path):
    if st.IsAssembly_s(l):
        cs = TDF_LabelSequence(); st.GetComponents_s(l, cs)
        for i in range(1, cs.Length() + 1):
            c = cs.Value(i); ref = TDF_Label(); st.GetReferredShape_s(c, ref)
            walk(ref, loc.Multiplied(st.GetLocation_s(c)), path + [name(c)])
    else:
        sh = st.GetShape_s(l).Moved(loc)
        ex = TopExp_Explorer(sh, TopAbs_SOLID); k = 0
        while ex.More():
            s = ex.Current(); k += 1
            b = Bnd_Box(); BRepBndLib.Add_s(s, b, True); x0, y0, z0, x1, y1, z1 = b.Get()
            g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g)
            rows.append((" / ".join(path) + (f" #{k}" if k > 1 else ""), name(l), x0, x1, y0, y1, z0, z1, g.Mass() / 1e3))
            ex.Next()
top = TDF_LabelSequence(); st.GetFreeShapes(top)
for i in range(1, top.Length() + 1):
    walk(top.Value(i), TopLoc_Location(), [name(top.Value(i))])
print(f"{'component path':60s} {'x':>15s} {'y':>15s} {'z':>15s} {'V cm3':>8s}")
for p, n, x0, x1, y0, y1, z0, z1, v in rows:
    print(f"{p}\n       {x0:7.1f}..{x1:6.1f} {y0:7.1f}..{y1:6.1f} {z0:7.1f}..{z1:6.1f} {v:8.1f}")
print(len(rows), "solids")
