import os
import tempfile
from electrothermal import powers, transfer

for i, p in enumerate(powers([[0,0],[.37,.37],[1,1]], 1)):
    assert abs(p-((i+1)**3-i**3)/300) < 1e-12

with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    result = transfer(dict(format="lab.circuit/1", seconds=1, probe=1, parts=[
        dict(kind="V", a=1, b=0, value=5), dict(kind="R", a=1, b=0, value=5),
        dict(kind="R", a=1, b=2, value=1000), dict(kind="C", a=2, b=0, value=.001)]))
    assert abs(result["rise_K"]-.5) < 1e-6
    from electrothermal import coupled
    import math
    request = dict(result["circuit"]["spec"], alpha_per_K=.02)
    feedback = coupled(request)
    # For constant V and linear heating, R/R0 = 1 + alpha * rise/2.
    expected = 1/(1+math.sqrt(1.02))
    assert abs(feedback["rise_K"]-expected) < 1e-6
    assert 1 < len(feedback["iterations"]) <= 8
    assert request["parts"][1]["value"] == 5
    assert feedback["iterations"][-1]["residual"] <= 1e-7
