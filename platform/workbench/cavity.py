"""OpenFOAM icoFoam lid-driven square cavity, SI."""
import math
import re
from pathlib import Path


def write(path, body, kind="dictionary"):
    p = Path(path)
    p.parent.mkdir(exist_ok=True)
    p.write_text("FoamFile\n{\n version 2.0; format ascii; class "+kind+
                 "; object "+p.name+";\n}\n"+body+"\n")


def cavity(speed):
    from engines import command
    import os
    os.environ.setdefault("WM_PROJECT_DIR", "/usr/share/openfoam")
    os.environ.setdefault("FOAM_ETC", "/usr/share/openfoam/etc")
    write("system/blockMeshDict", """
scale 0.1;
vertices ((0 0 0)(1 0 0)(1 1 0)(0 1 0)(0 0 0.1)(1 0 0.1)(1 1 0.1)(0 1 0.1));
blocks (hex (0 1 2 3 4 5 6 7) (20 20 1) simpleGrading (1 1 1));
edges ();
boundary (
 lid { type wall; faces ((3 7 6 2)); }
 sides { type wall; faces ((0 4 7 3)(1 2 6 5)(0 1 5 4)); }
 planes { type empty; faces ((0 3 2 1)(4 5 6 7)); }
);
mergePatchPairs ();
""")
    write("system/controlDict", """
application icoFoam;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime 0.1;
deltaT 0.001;
writeControl timeStep;
writeInterval 5;
writeFormat ascii;
writePrecision 9;
""")
    write("system/fvSchemes", """
ddtSchemes { default Euler; }
gradSchemes { default Gauss linear; }
divSchemes { default none; div(phi,U) Gauss linear; }
laplacianSchemes { default Gauss linear orthogonal; }
interpolationSchemes { default linear; }
snGradSchemes { default orthogonal; }
""")
    write("system/fvSolution", """
solvers {
 p { solver PCG; preconditioner DIC; tolerance 1e-8; relTol 0; }
 pFinal { $p; relTol 0; }
 U { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0; }
}
PISO { nCorrectors 2; nNonOrthogonalCorrectors 0; pRefCell 0; pRefValue 0; }
""")
    write("constant/transportProperties", "nu [0 2 -1 0 0 0 0] 0.001;")
    write("0/p", """dimensions [0 2 -2 0 0 0 0];
internalField uniform 0;
boundaryField { lid { type zeroGradient; } sides { type zeroGradient; } planes { type empty; } }
""", "volScalarField")
    write("0/U", """dimensions [0 1 -1 0 0 0 0];
internalField uniform (0 0 0);
boundaryField {
 lid { type fixedValue; value uniform (SPEED 0 0); }
 sides { type fixedValue; value uniform (0 0 0); }
 planes { type empty; }
}
""".replace("SPEED", str(speed)), "volVectorField")
    command("blockMesh")
    command("icoFoam")
    samples = [[0., 0.]]
    for path in Path(".").glob("0.*/U"):
        raw = path.read_text().split("internalField")[1].split(";")[0]
        velocities = re.findall(r"\(([^()]+)\)", raw)
        if len(velocities) != 400:
            raise ValueError("Unexpected velocity field")
        samples.append([float(path.parent.name), max(math.hypot(*map(float, v.split())) for v in velocities)])
    return sorted(samples)
