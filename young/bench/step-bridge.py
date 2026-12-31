"""Local OpenCASCADE bridge. Requires the gmsh Python module. All STEP dimensions in mm."""
import argparse
import json
import math
from pathlib import Path
import gmsh


def inspect(path):
    if path.suffix.lower() not in {'.stp', '.step'} or path.stat().st_size > 25000000:
        raise ValueError('Expected STEP file up to 25 MB')
    occ = gmsh.model.occ
    occ.importShapes(str(path))
    occ.synchronize()
    solids = gmsh.model.getEntities(3)
    if not solids:
        raise ValueError('No solids found')
    return dict(solids=len(solids), volume_mm3=sum(occ.getMass(*v) for v in solids),
                bounds_mm=gmsh.model.getBoundingBox(-1, -1))


def create(source, target):
    if source.stat().st_size > 64000:
        raise ValueError('Oversized project')
    project = json.loads(source.read_text())
    if project['format'] != 'lab.interferometer/1':
        raise ValueError('Unsupported project')
    d = project['design']
    limits = {'length':(30,300),'diameter':(12,60),'bore':(2,40),'flange':(16,100),'shoulder':(3,20)}
    for k,(lo,hi) in limits.items():
        if type(d[k]) is not int or not lo <= d[k] <= hi:
            raise ValueError(k)
    L,D,B,F,S = [d[k] for k in limits]
    if D-B<4 or F-D<4 or d['profile'] not in ['Round','Square']:
        raise ValueError('Invalid section')
    occ = gmsh.model.occ
    def stock(width,length):
        r = width/2
        if d['profile']=='Round':
            return occ.addCylinder(0,0,0,length,0,0,r)
        return occ.addBox(0,-r,-r,length,width,width)
    unite,_ = occ.fuse([(3,stock(D,L))],[(3,stock(F,S))])
    occ.cut(unite,[(3,occ.addCylinder(-1,0,0,L+2,0,0,B/2))])
    occ.synchronize()
    factor = math.pi/4 if d['profile']=='Round' else 1
    expected = factor*(D*D*(L-S)+F*F*S)-math.pi*B*B*L/4
    gmsh.write(str(target))
    gmsh.clear()
    result = inspect(target)
    if result['solids']!=1 or not math.isclose(result['volume_mm3'],expected,rel_tol=1e-7):
        raise ValueError('STEP round-trip volume mismatch')
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('--export',type=Path)
    args=parser.parse_args()
    if args.export and (args.export.exists() or args.export.suffix.lower() not in {'.step','.stp'}):
        parser.error('Choose a new STEP output file')
    gmsh.initialize([])
    try:
        gmsh.option.setNumber('General.Terminal',0)
        print(json.dumps(create(args.input,args.export) if args.export else inspect(args.input)))
    finally:
        gmsh.finalize()
