"""Optional external Gmsh integration check. Run from young/bench with gmsh installed."""
import math
import pathlib
import subprocess
import tempfile

import gmsh

source = """import {plate} from './plate.mjs'
console.log(plate({length:160,width:100,thickness:10,diameter:8,edge:14,mesh:5}).geo)"""
geo = subprocess.check_output(['node', '--input-type=module', '-e', source])
with tempfile.TemporaryDirectory() as directory:
    file = pathlib.Path(directory) / 'plate.geo'
    file.write_bytes(geo)
    gmsh.initialize()
    try:
        gmsh.option.setNumber('General.Terminal', 0)
        gmsh.open(str(file))
        model = gmsh.model
        assert len(model.getEntities(3)) == 1
        assert {model.getPhysicalName(d, t) for d,t in model.getPhysicalGroups()} == {'plate','base','top'}
        volume = model.occ.getMass(*model.getEntities(3)[0])
        assert math.isclose(volume, (0.16 * 0.1 - math.pi * 0.008 ** 2) * 0.01, rel_tol=1e-8)
        for tag in [2, 3]:
            assert len(model.getEntitiesForPhysicalGroup(2,tag)) == 1
        model.mesh.generate(3)
        tags = model.mesh.getElementsByType(4)[0]
        assert len(tags) and min(model.mesh.getElementQualities(tags,'minSJ')) > 0
        print(f'{len(tags)} tetrahedra, CAD volume {volume:.10f} cubic metres')
    finally:
        gmsh.finalize()
