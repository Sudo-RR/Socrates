import math
import os
import sys
import tempfile
from engines import run

for name in sys.argv[1:]:
    with tempfile.TemporaryDirectory() as tmp:
        original = os.getcwd()
        os.chdir(tmp)
        try:
            points = run(name, 1 if name in ("meep", "foam") else 10 if name=="precice" else .25)["samples"]
            print(name, len(points), points[-1])
            if name == "foam":
                assert len(points)==21 and .4 < points[-1][1] < 1.1
            elif name == "meep":
                assert max(abs(y) for x,y in points) > .01
            elif name == "precice":
                assert len(points)==11 and all(abs(x-y)<1e-6 for x,y in points)
            else:
                assert abs(points[-1][0]-1)<1e-5
                assert max(abs(y-1+math.exp(-4*x)) for x,y in points)<.003
        finally:
            os.chdir(original)
