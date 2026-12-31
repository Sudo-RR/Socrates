"""Fixed benchmark load cases. Do not accept arbitrary solver decks."""
from pathlib import Path
import subprocess
import numpy as np


def run(*args):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, timeout=75)
    if result.returncode:
        raise ValueError(result.stdout[-2000:])


def elastic(points, cells, faces, groups, cfg):
    left, right = [np.unique(faces[groups == k]) + 1 for k in (1, 2)]
    axis = "xyz".index(cfg["load_axis"])
    with open("bar.inp", "w") as f:
        print("*HEADING\nLab tensile test\n*NODE,NSET=ALLN", file=f)
        for i, xyz in enumerate(points, 1):
            print(i, *("%.10g" % x for x in xyz), sep=",", file=f)
        print("*ELEMENT,TYPE=C3D4,ELSET=BODY", file=f)
        for i, ids in enumerate(cells, 1):
            print(i, *(ids+1), sep=",", file=f)
        print(f"*MATERIAL,NAME=METAL\n*ELASTIC\n{cfg['young_Pa']},{cfg['poisson']}\n*SOLID SECTION,ELSET=BODY,MATERIAL=METAL", file=f)
        print("*BOUNDARY", file=f)
        for i in left:
            print(f"{i},1,3,0.", file=f)
        print("*STEP\n*STATIC\n*CLOAD", file=f)
        weights = np.ones(len(right))
        if cfg["distribution"] == "traction":
            triangles = faces[groups==2]
            a,b,c = points[triangles].transpose(1,0,2)
            area = np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
            weights = np.bincount(triangles.ravel(), weights=np.repeat(area/3,3),
                                  minlength=len(points))[right-1]
        for i, share in zip(right, weights/weights.sum()):
            print(f"{i},{axis+1},{cfg['load_N']*share:.10g}", file=f)
        print("*NODE PRINT,NSET=ALLN\nU\n*END STEP", file=f)
    run("ccx", "bar")
    u = np.full_like(points, np.nan)
    for line in Path("bar.dat").read_text().splitlines():
        data = line.split()
        if len(data) == 4 and data[0].isdigit():
            u[int(data[0])-1] = [float(v) for v in data[1:]]
    return f"U{cfg['load_axis']}_m", u[:, axis]


def thermal(points, cells, faces, groups, cfg):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    boundary = [(int(g), ids) for ids, g in zip(faces, groups) if g]
    owners = {}
    for i, row in enumerate(cells, 1):
        for j in range(4):
            owners[tuple(sorted(np.delete(row, j)))] = i
    Path("mesh.header").write_text(f"{len(points)} {len(cells)} {len(boundary)}\n2\n303 {len(boundary)}\n504 {len(cells)}\n")
    with open("mesh.nodes", "w") as f:
        for i, xyz in enumerate(points, 1):
            print(i, -1, *xyz, file=f)
    with open("mesh.elements", "w") as f:
        for i, ids in enumerate(cells, 1):
            print(i, 1, 504, *(ids+1), file=f)
    with open("mesh.boundary", "w") as f:
        for i, (g, ids) in enumerate(boundary, 1):
            print(i, g, owners[tuple(sorted(ids))], 0, 303, *(ids+1), file=f)
    end_condition = f"Temperature = {cfg['right_K']}"
    if cfg["end"] == "convection":
        end_condition = (f"Heat Transfer Coefficient = {cfg['film_W_m2K']}\n"
                         f"  External Temperature = {cfg['right_K']}")
    Path("heat.sif").write_text(f'''Header
  Mesh DB "." "."
End
Simulation
  Coordinate System = Cartesian 3D
  Simulation Type = Steady State
  Steady State Max Iterations = 1
  Output Intervals = 1
End
Body 1
  Target Bodies(1) = 1
  Equation = 1
  Material = 1
End
Equation 1
  Active Solvers(2) = 1 2
End
Material 1
  Heat Conductivity = {cfg["conductivity_W_mK"]}
  Density = 7800.0
  Heat Capacity = 470.0
End
Solver 1
  Equation = Heat Equation
  Procedure = "HeatSolve" "HeatSolver"
  Variable = Temperature
  Linear System Solver = Iterative
  Linear System Iterative Method = CG
  Linear System Preconditioning = ILU0
  Linear System Max Iterations = {cfg["iterations"]}
  Linear System Convergence Tolerance = {cfg["tolerance"]}
  Linear System Abort Not Converged = True
End
Solver 2
  Exec Solver = After Simulation
  Equation = Result Output
  Procedure = "ResultOutputSolve" "ResultOutputSolver"
  Output File Name = "heat"
  Vtu Format = True
  Binary Output = False
End
Boundary Condition 1
  Target Boundaries(1) = 1
  Temperature = {cfg["left_K"]}
End
Boundary Condition 2
  Target Boundaries(1) = 2
  {end_condition}
End
''')
    run("ElmerSolver", "heat.sif")
    reader = vtk.vtkXMLUnstructuredGridReader()
    reader.SetFileName(str(next(Path(".").glob("heat*.vtu"))))
    reader.Update()
    grid = reader.GetOutput()
    data = grid.GetPointData()
    field = next(data.GetArray(i) for i in range(data.GetNumberOfArrays())
                 if data.GetArrayName(i).lower() == "temperature")
    # VTU may downcast coordinates to Float32 or round ASCII decimals.
    # Reject ambiguous matches rather than silently swapping nodal values.
    from vtk.util.numpy_support import numpy_to_vtk
    coords = vtk.vtkPoints()
    coords.SetData(numpy_to_vtk(points, deep=True))
    cloud = vtk.vtkPolyData()
    cloud.SetPoints(coords)
    locator = vtk.vtkStaticPointLocator()
    locator.SetDataSet(cloud)
    locator.BuildLocator()
    result = np.full(len(points), np.nan)
    tolerance = max(1e-12, np.max(abs(points))*2e-6)
    seen = set()
    if grid.GetNumberOfPoints() != len(points) or field.GetNumberOfTuples() != len(points):
        raise ValueError("Elmer changed the mesh size")
    for xyz, value in zip(vtk_to_numpy(grid.GetPoints().GetData()), vtk_to_numpy(field)):
        candidates = vtk.vtkIdList()
        locator.FindPointsWithinRadius(tolerance, xyz, candidates)
        if candidates.GetNumberOfIds() != 1 or candidates.GetId(0) in seen:
            raise ValueError("Ambiguous or missing Elmer point")
        i = candidates.GetId(0)
        seen.add(i)
        result[i] = value
    return "temperature_K", result

# Default, minimum and maximum in SI units.
CHOICES = {"support_axis": ("x","y","z"), "load_axis": ("x","y","z"),
           "distribution": ("nodal","traction"), "end": ("fixed","convection"),
           "support_side": ("min","max")}
LIMITS = {
    "film_W_m2K": (100, 1e-6, 1e8),
    "young_Pa": (2.1e11, 1, 1e14), "poisson": (.3, -.99, .499),
    "load_N": (100, -1e9, 1e9), "conductivity_W_mK": (45, 1e-6, 1e6),
    "left_K": (300, 0, 1e5), "right_K": (350, 0, 1e5),
    "tolerance": (1e-12, 1e-15, .001), "iterations": (2000, 1, 10000),
}


def settings(raw):
    if not isinstance(raw, dict) or raw.keys() - LIMITS.keys() - CHOICES.keys():
        raise ValueError("Unknown solver settings")
    result = {}
    for key, choices in CHOICES.items():
        value = raw.get(key, choices[0])
        if value not in choices:
            raise ValueError("Invalid "+key)
        result[key] = value
    for key, (default, lo, hi) in LIMITS.items():
        value = raw.get(key, default)
        if type(value) not in (int, float) or not lo <= value <= hi:
            raise ValueError(f"{key} must be between {lo} and {hi}")
        result[key] = value
    if type(result["iterations"]) is not int:
        raise ValueError("Expected integer iteration limit")
    return result
