"""Export the workbench's VTK surface as an OpenUSD stage."""
from pxr import Usd, UsdGeom, Vt


def export(result):
    stage = Usd.Stage.CreateNew("part.usda")
    UsdGeom.SetStageMetersPerUnit(stage, 1.)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    mesh = UsdGeom.Mesh.Define(stage, "/Part")
    stage.SetDefaultPrim(mesh.GetPrim())
    s = result["surface"]
    mesh.CreatePointsAttr(s["points"])
    mesh.CreateFaceVertexIndicesAttr([i for tri in s["faces"] for i in tri])
    mesh.CreateFaceVertexCountsAttr([3]*len(s["faces"]))
    mesh.CreateSubdivisionSchemeAttr("none")
    mesh.CreateDoubleSidedAttr(True)
    mesh.GetPrim().SetCustomDataByKey("field", result["field"])
    mesh.GetPrim().SetCustomDataByKey("verification", "unverified")
    mesh.CreateDisplayColorPrimvar("vertex").Set([(x, .45, 1-x) for x in
        ((v-result["low"])/(result["high"]-result["low"] or 1) for v in s["values"])])
    from pxr import Sdf
    UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("fieldValue", Sdf.ValueTypeNames.DoubleArray,
                                            "vertex").Set(Vt.DoubleArray(s["values"]))
    stage.GetRootLayer().Save()
