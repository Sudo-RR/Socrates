import unittest
import math
from composition import execute

def design():
    return {"graph":{"format":"lab.experiment/1","nodes":{
        "h":{"component":"heater"},"b":{"component":"thermal_body"},"p":{"component":"temperature_probe"},
        "v":{"component":"voltage_source"},"r":{"component":"rc_response"}},
        "edges":[{"from":"h","output":"power","to":"b","input":"power"},
                 {"from":"b","output":"rise","to":"p","input":"rise"},
                 {"from":"v","output":"voltage","to":"r","input":"drive"}]},
        "parameters":{"h":{"power":10},"b":{},"p":{},"v":{"voltage":5},"r":{"tau":.25}}}

class CompositionTests(unittest.TestCase):
    def test_native(self):
        result=execute(design())
        self.assertAlmostEqual(result["traces"]["r"]["samples"][-1][1],5*(1-math.exp(-4)),delta=.015)
        self.assertAlmostEqual(result["traces"]["p"]["samples"][-1][1],1,places=5)
        self.assertEqual(result["traces"]["p"],result["traces"]["b"])
    def test_electrothermal(self):
        spec=design()
        spec["graph"]["nodes"]["h"]["component"]="resistive_heater"
        spec["graph"]["edges"].append({"from":"v","output":"voltage","to":"h","input":"voltage"})
        spec["parameters"]["h"]={"resistance":2.5}
        result=execute(spec)
        self.assertAlmostEqual(result["constants"]["h"],10)
        self.assertAlmostEqual(result["traces"]["p"]["samples"][-1][1],1,places=5)
        spec["parameters"]["v"]["voltage"]=0
        with self.assertRaises(ValueError):
            execute(spec,solve=lambda *_: self.fail("Invalid power reached solver"))

    def test_transient_energy(self):
        spec=design()
        spec["graph"]["nodes"]={"v":{"component":"voltage_schedule"},"h":{"component":"scheduled_heater"},"b":{"component":"scheduled_body"},"p":{"component":"temperature_probe"}}
        spec["graph"]["edges"]=[{"from":"v","output":"voltage","to":"h","input":"voltage"},{"from":"h","output":"power","to":"b","input":"power"},{"from":"b","output":"rise","to":"p","input":"rise"}]
        spec["parameters"]={"v":{"volts":[0,5]*5},"h":{"resistance":2.5},"b":{},"p":{}}
        result=execute(spec)
        self.assertAlmostEqual(result["traces"]["p"]["input_energy_J"],5)
        self.assertAlmostEqual(result["traces"]["p"]["samples"][-1][1],.5)
        spec["parameters"]["h"]["resistance"]=.1
        with self.assertRaises(ValueError):
            execute(spec,solve_schedule=lambda *_: self.fail("Invalid schedule reached solver"))

    def test_preflight(self):
        spec=design()
        spec["parameters"]["r"]["tau"]=0
        with self.assertRaises(ValueError):
            execute(spec,solve=lambda *_: self.fail("Solver invoked before validation"))

if __name__=="__main__":
    unittest.main()
