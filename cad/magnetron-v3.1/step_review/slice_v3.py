import sys, numpy as np, pickle
from step_inventory_lib import load
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
rows = load(sys.argv[1])
out = {}
for path, s in rows:
    BRepMesh_IncrementalMesh(s, 0.05, False, 0.2, True)
    tris = []
    ex = TopExp_Explorer(s, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current()); loc = TopLoc_Location()
        T = BRep_Tool.Triangulation_s(f, loc)
        if T is not None:
            tr = loc.Transformation()
            P = np.array([[q.X(), q.Y(), q.Z()] for q in (T.Node(i).Transformed(tr) for i in range(1, T.NbNodes() + 1))])
            idx = np.array([T.Triangle(j).Get() for j in range(1, T.NbTriangles() + 1)]) - 1
            tris.append(P[idx])
        ex.Next()
    tris = np.concatenate(tris) if tris else np.zeros((0, 3, 3))
    y = tris[:, :, 1]
    segs = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        m = (y[:, i] < 0) != (y[:, j] < 0)
        u = (y[m, i] / (y[m, i] - y[m, j]))[:, None]
        segs.append((np.nonzero(m)[0], tris[m, i] + u * (tris[m, j] - tris[m, i])))
    pts = {}
    for ids, p in segs:
        for k, q in zip(ids, p): pts.setdefault(k, []).append((q[0], q[2]))
    out[path] = np.array([v for v in pts.values() if len(v) == 2])
    print(path.split(" / ")[-1], len(tris), "triangles", len(out[path]), "segments", flush=True)
pickle.dump(out, open("section_xz_v3.pkl", "wb"))
print("done")
