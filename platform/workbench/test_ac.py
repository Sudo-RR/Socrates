import math
import os
import tempfile
from circuit import run

with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    spec = dict(format="lab.circuit/1",analysis="ac",seconds=1,probe=2,parts=[
        dict(kind="S",a=1,b=0,value=1,hz=10),
        dict(kind="R",a=1,b=2,value=1000),
        dict(kind="C",a=2,b=0,value=1e-6)])
    samples=run(spec)["samples"]
    assert len(samples)>200
    for f,v in samples:
        assert abs(v-1/math.hypot(1,2*math.pi*f*.001))<1e-6
    spec.update(analysis="transient", seconds=.01)
    spec["parts"].extend([dict(kind="D",a=2,b=0,value=1),
                          dict(kind="L",a=1,b=3,value=.01),
                          dict(kind="Q",a=3,b=0,base=2,value=1)])
    assert run(spec)["samples"]
