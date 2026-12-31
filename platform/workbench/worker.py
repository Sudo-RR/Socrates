import base64
import json
import sys
from pathlib import Path

import gmsh
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy

from geometry import build, mesh
from solvers import thermal, elastic, settings


def field(points, cells, name, values):
    grid = vtk.vtkUnstructuredGrid()
    xyz = vtk.vtkPoints()
    xyz.SetData(numpy_to_vtk(points, deep=True))
    grid.SetPoints(xyz)
    elements = vtk.vtkCellArray()
    elements.SetData(numpy_to_vtkIdTypeArray(np.arange(len(cells)+1, dtype=np.int64)*4, deep=True),
                     numpy_to_vtkIdTypeArray(cells.astype(np.int64).ravel(), deep=True))
    grid.SetCells(vtk.VTK_TETRA, elements)
    arr = numpy_to_vtk(values, deep=True)
    arr.SetName(name)
    grid.GetPointData().SetScalars(arr)
    writer = vtk.vtkXMLUnstructuredGridWriter()
    writer.SetInputData(grid)
    writer.SetFileName("field.vtu")
    if not writer.Write():
        raise IOError("VTK export failed")
    skin = vtk.vtkDataSetSurfaceFilter()
    skin.SetInputData(grid)
    skin.Update()
    poly = skin.GetOutput()
    return dict(points=vtk_to_numpy(poly.GetPoints().GetData()).tolist(),
                values=vtk_to_numpy(poly.GetPointData().GetScalars()).tolist(),
                faces=vtk_to_numpy(poly.GetPolys().GetConnectivityArray()).reshape(-1, 3).tolist())


def study(project, mode):
    project = project.copy()
    if project.get("mates") and mode != "mesh":
        raise ValueError("Assembly contact and support conditions are unspecified. Mesh only.")
    cfg = settings(project.pop("physics", {}))
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        h, volume = build(project)
        points, cells, faces, groups = mesh(h)
        coord = points[:, "xyz".index(cfg["support_axis"])]
        ends = [coord.min(), coord.max()]
        if cfg["support_side"] == "max":
            ends.reverse()
        groups.fill(0)
        for group, end in enumerate(ends, 1):
            groups[np.all(abs(coord[faces]-end) < 1e-9, axis=1)] = group
        gmsh.write("part.msh")
    finally:
        gmsh.finalize()
    if mode == "mesh":
        name, values = "x_m", points[:, 0]
    else:
        if not {1, 2}.issubset(groups):
            raise ValueError("Solver requires planar faces at both selected extrema")
        name, values = {"elastic": elastic, "thermal": thermal}[mode](points, cells, faces, groups, cfg)
    if not np.isfinite(values).all():
        raise ValueError("Missing or nonfinite nodal solution")
    surface = field(points, cells, name, values)
    files = {n: base64.b64encode(Path(n).read_bytes()).decode()
             for n in ("part.step", "part.msh", "field.vtu")}
    return dict(physics=cfg, field=name, surface=surface, files=files, volume_m3=volume,
                nodes=len(points), tetrahedra=len(cells), low=float(values.min()),
                high=float(values.max()), origin="synthetic", verification="unverified")


if __name__ == "__main__":
    result = study(json.load(sys.stdin), sys.argv[1])
    import importlib.util
    if importlib.util.find_spec("pxr"):
        from scene import export
        export(result)
        result["files"]["part.usda"] = base64.b64encode(Path("part.usda").read_bytes()).decode()
    Path("result.json").write_text(json.dumps(result, allow_nan=False))
