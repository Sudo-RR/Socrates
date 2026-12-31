import json
import os
import tempfile
from pathlib import Path
from pxr import Usd, UsdGeom
from scene import export
from worker import study

part = json.loads(Path("part.json").read_text())
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    result = study(part, "mesh")
    export(result)
    stage = Usd.Stage.Open("part.usda")
    mesh = UsdGeom.Mesh(stage.GetDefaultPrim())
    assert UsdGeom.GetStageMetersPerUnit(stage) == 1
    assert len(mesh.GetFaceVertexCountsAttr().Get()) == len(result["surface"]["faces"])
    assert list(UsdGeom.PrimvarsAPI(mesh).GetPrimvar("fieldValue").Get()) == result["surface"]["values"]
