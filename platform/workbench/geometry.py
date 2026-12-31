"""All coordinates in metres. The two end groups are planar x extrema."""
from sketch_profile import validate
import math
import gmsh
import numpy as np


def number(v):
    if type(v) not in (float, int) or not math.isfinite(v) or abs(v) > 10:
        raise ValueError("Expected a finite dimension within 10 m")
    return v


def solid(p):
    if set(p) != {"format", "size", "features"} or p["format"] != "lab.part/1":
        raise ValueError("Unknown part format")
    h = number(p["size"])
    if not isinstance(p["features"], list) or not 1 <= len(p["features"]) <= 32 or h < 1e-5:
        raise ValueError("Use 1–32 features and mesh size >= 10 µm")
    occ = gmsh.model.occ
    ops = {"add": occ.fuse, "cut": occ.cut, "common": occ.intersect}
    solids = []
    for f in p["features"]:
        if f["shape"] == "step":
            import base64
            from pathlib import Path
            if solids or set(f) != {"shape","op","data","scale"} or f["op"] != "add":
                raise ValueError("STEP must be the initial body")
            scale = number(f["scale"])
            data = base64.b64decode(f["data"], validate=True)
            if scale <= 0 or len(data)>600000 or not data.lstrip().startswith(b"ISO-10303-21;"):
                raise ValueError("Expected STEP under 600 kB and positive scale")
            Path("source.step").write_bytes(data)
            solids = occ.importShapes("source.step", highestDimOnly=True)
            if len(solids)!=1 or solids[0][0]!=3:
                raise ValueError("Expected one STEP solid")
            occ.dilate(solids,0,0,0,scale,scale,scale)
            continue
        if f["shape"] in ("fillet","chamfer"):
            if not solids or set(f)!={"shape","op","size"} or f["op"]!="finish" or number(f["size"])<=0:
                raise ValueError("Expected body and positive edge size")
            occ.synchronize()
            faces = gmsh.model.getBoundary(solids, oriented=False)
            edges = {edge:face for dim,face in faces for _,edge in
                     gmsh.model.getBoundary([(dim,face)], oriented=False)}
            tag = solids[0][1]
            if f["shape"]=="fillet":
                solids = occ.fillet([tag],list(edges),[f["size"]])
            else:
                solids = occ.chamfer([tag],list(edges),list(edges.values()),[f["size"]])
            if len(solids)!=1 or solids[0][0]!=3:
                raise ValueError("Edge finish failed")
            continue
        dims = {"extrusion": "height", "box": "dx dy dz", "sphere": "radius", "cylinder": "radius height"}[f["shape"]].split()
        if set(f) - ({"vertices"} if f["shape"] == "extrusion" else set()) != {"shape", "op", "x", "y", "z", *dims}:
            raise ValueError("Unexpected feature fields")
        xyz = [number(f[k]) for k in "xyz"]
        d = [number(f[k]) for k in dims]
        if min(d) <= 1e-6:
            raise ValueError("Positive feature dimensions above 1 µm required")
        if f["shape"] == "box":
            tag = occ.addBox(*xyz, *d)
        elif f["shape"] == "extrusion":
            points = validate(f.get("vertices"))
            ids = [occ.addPoint(xyz[0]+x, xyz[1]+y, xyz[2]) for x,y in points]
            lines = [occ.addLine(a,b) for a,b in zip(ids, ids[1:]+ids[:1])]
            face = occ.addPlaneSurface([occ.addCurveLoop(lines)])
            tag, = [i for dim,i in occ.extrude([(2,face)], 0,0,d[0]) if dim == 3]
        elif f["shape"] == "sphere":
            tag = occ.addSphere(*xyz, d[0])
        else:
            tag = occ.addCylinder(*xyz, 0, 0, d[1], d[0])
        if not solids and f["op"] != "add":
            raise ValueError("First feature must add material")
        tool = [(3, tag)]
        solids = ops[f["op"]](solids, tool)[0] if solids else tool
        if len(solids) != 1 or solids[0][0] != 3:
            raise ValueError("Each operation must produce one connected solid")
    return solids[0]


def build(p):
    p = p.copy()
    mates = p.pop("mates", [])
    if not isinstance(mates, list) or len(mates) > 7:
        raise ValueError("Maximum eight assembly bodies")
    occ = gmsh.model.occ
    h = number(p["size"])
    bodies = [solid(p)]
    boxes = [np.array(occ.getBoundingBox(*bodies[0])).reshape(2, 3)]
    for mate in mates:
        if set(mate)-{"angle_deg","spin"} != {"features", "axis", "gap"} or mate["axis"] not in ("x","y","z"):
            raise ValueError("Expected axis, gap and component features")
        gap = number(mate["gap"])
        if gap < 1e-5:
            raise ValueError("Assembly gaps must be at least 10 µm")
        body = solid(dict(p, features=mate["features"]))
        box = np.array(occ.getBoundingBox(*body)).reshape(2, 3)
        angle = mate.get("angle_deg",0)
        spin = mate.get("spin","z")
        if type(angle) not in (int,float) or not -360 <= angle <= 360 or spin not in ("x","y","z"):
            raise ValueError("Invalid rotation")
        if angle:
            occ.rotate([body], *box.mean(axis=0), *np.eye(3)["xyz".index(spin)], math.radians(angle))
            box = np.array(occ.getBoundingBox(*body)).reshape(2,3)
        axis = "xyz".index(mate["axis"])
        prior = boxes[-1]
        delta = prior.mean(axis=0) - box.mean(axis=0)
        delta[axis] = prior[1,axis] + gap - box[0,axis]
        box += delta
        for other in boxes:
            if np.all(box[1] >= other[0]) and np.all(other[1] >= box[0]):
                raise ValueError("Assembly bounding boxes intersect")
        occ.translate([body], *delta)
        boxes.append(box)
        bodies.append(body)
    occ.synchronize()
    volume = sum(occ.getMass(*body) for body in bodies)
    if sum(np.prod(np.maximum(1, (b[1]-b[0])/h)) for b in boxes) > 30000:
        raise ValueError("Mesh budget exceeded. Increase element size.")
    gmsh.write("part.step")
    return h, volume


def mesh(h):
    opt = gmsh.option.setNumber
    opt("Mesh.MeshSizeMin", h)
    opt("Mesh.MeshSizeMax", h)
    opt("Mesh.ElementOrder", 1)
    m = gmsh.model.mesh
    m.generate(3)
    tags, points, _ = m.getNodes()
    if len(tags) > 80000:
        raise ValueError("Too many nodes")
    points = points.reshape(-1, 3)
    idx = {int(k): i for i, k in enumerate(tags)}

    def elements(kind, width):
        data = m.getElementsByType(kind)[1]
        return np.array([idx[int(i)] for i in data], dtype=int).reshape(-1, width)

    cells, faces = elements(4, 4), elements(2, 3)
    if not len(cells) or len(cells) > 200000:
        raise ValueError("Expected 1–200000 tetrahedra")
    x = points[:, 0]
    groups = np.zeros(len(faces), dtype=int)
    for group, end in enumerate([x.min(), x.max()], 1):
        groups[np.all(abs(x[faces]-end) < 1e-9, axis=1)] = group
    return points, cells, faces, groups
