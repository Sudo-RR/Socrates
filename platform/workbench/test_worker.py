import json
import os
import tempfile
from pathlib import Path
import sys
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from worker import study

part = json.loads(Path("part.json").read_text())
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    for mode in sys.argv[1:] or ["mesh"]:
        result = study(part, mode)
        assert abs(result["volume_m3"]-4e-5) < 1e-12
        assert len(result["surface"]["faces"]) > 10
        r = vtk.vtkXMLUnstructuredGridReader()
        r.SetFileName("field.vtu")
        r.Update()
        grid = r.GetOutput()
        assert grid.GetNumberOfCells() == result["tetrahedra"]
        x = vtk_to_numpy(grid.GetPoints().GetData())[:, 0]
        u = vtk_to_numpy(grid.GetPointData().GetScalars())
        if mode == "thermal":
            assert np.max(abs(u-300-500*x)) < 0.002
        if mode == "elastic":
            end = u[x > 0.099999].mean()
            assert abs(end/(100*0.1/(4e-4*2.1e11))-1) < 0.12, end
        if mode == "elastic":
            doubled = study(dict(part, physics={"young_Pa": 1.05e11}), mode)
            assert abs(doubled["high"]/result["high"] - 2) < .001
        if mode == "thermal":
            reversed_field = study(dict(part, physics={"left_K": 400, "right_K": 290}), mode)
            assert abs(reversed_field["high"] - 400) < .002
            assert abs(reversed_field["low"] - 290) < .002
        if mode == "thermal":
            film = study(dict(part, physics={"end":"convection","film_W_m2K":450}),mode)
            assert abs(film["high"]-325)<.01, film["high"]
            reverse = study(dict(part,physics={"support_axis":"y","support_side":"max"}),mode)
            for xyz,val in zip(reverse["surface"]["points"],reverse["surface"]["values"]):
                assert abs(val-(350-2500*xyz[1]))<.01
        if mode == "elastic":
            transverse = study(dict(part,physics={"load_axis":"y","distribution":"traction"}),mode)
            assert transverse["field"]=="Uy_m" and transverse["high"]>0
        print(mode, result["nodes"], result["low"], result["high"])
    part["features"].append(dict(shape="cylinder", op="cut", x=.05, y=.01, z=-.01,
                                  radius=.004, height=.04))
    assert abs(study(part, "mesh")["volume_m3"]-(4e-5-np.pi*.004**2*.02)) < 1e-12
    prism = dict(shape="extrusion", op="add", x=0, y=0, z=0, height=.02,
                 vertices=[[0,0],[.04,0],[.04,.02],[.02,.02],[.02,.04],[0,.04]])
    example = dict(part, features=[prism])
    assert abs(study(example, "mesh")["volume_m3"]-2.4e-5) < 1e-12
    prism["vertices"] = [[0,0],[.04,.04],[0,.04],[.04,0]]
    try:
        study(example, "mesh")
    except ValueError as exc:
        assert "intersects" in str(exc)
    else:
        raise AssertionError("Accepted self intersection")
    bar = dict(part, features=part["features"][:1])
    pair = dict(bar, mates=[dict(features=bar["features"], axis="y", gap=.01)])
    result = study(pair, "mesh")
    assert abs(result["volume_m3"]-8e-5) < 1e-12
    xyz = np.array(result["surface"]["points"])
    assert abs(np.ptp(xyz[:,1])-.05) < 1e-6
    for mode in ["elastic","thermal"]:
        try:
            study(pair, mode)
        except ValueError as exc:
            assert "Mesh only" in str(exc)
        else:
            raise AssertionError("Unsupported assembly solve")
    pair["mates"][0]["gap"] = 0
    try:
        study(pair, "mesh")
    except ValueError as exc:
        assert "gaps" in str(exc)
    else:
        raise AssertionError("Accepted zero gap")
    step = study(bar, "mesh")["files"]["part.step"]
    imported = dict(bar, features=[dict(shape="step",op="add",data=step,scale=1)])
    assert abs(study(imported,"mesh")["volume_m3"]-4e-5)<1e-10
    for shape in ("fillet","chamfer"):
        finished = dict(bar,features=bar["features"]+[dict(shape=shape,op="finish",size=.002)])
        assert 0 < study(finished,"mesh")["volume_m3"] < 4e-5
    pair["mates"][0].update(gap=.01,spin="z",angle_deg=90)
    assert abs(np.ptp(np.array(study(pair,"mesh")["surface"]["points"])[:,1])-.13)<1e-6
