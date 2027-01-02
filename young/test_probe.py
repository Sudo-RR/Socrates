import math
import unittest
import numpy as np
from agents.code_explorer import execute, probe, proposals, replay, summarise

META = dict(wavelength_nm=532, distance_mm=990, separation_um=150, slit_um=40, pitch_um=100,
            exposure_ms=10)


def data(v, envelope=True):
    x = np.linspace(-30000, 30000, 64)
    k = np.pi*x/(532*990)
    y = 1000*(np.sinc(40*k/np.pi)**2 if envelope else 1)*(1+v*np.cos(300*k)) + 100
    return summarise(x, y, [100.]*4, META)


class Probe(unittest.TestCase):
    def test_template_proposes_terms_from_raw_arrays(self):
        r = probe(data(.7))
        self.assertEqual(r["status"], "ok", r)
        self.assertEqual(r["mode"], "template")
        got = {(p["function"], p["multiple"], p["length"]) for p in proposals(r)}
        self.assertEqual(got, {("cos", 2, "d"), ("sinc2", 1, "a")})
        self.assertEqual({(p["function"]) for p in proposals(probe(data(.8, False)))}, {"cos"})
        self.assertTrue(replay(r, data(.7)))

    def test_isolation_fails_closed(self):
        small = dict(x=[1., 2.], y=[1., 2.], dark=[], meta={})
        for source in ["open('/etc/passwd')", "import socket", "result = data.__class__",
                       "result = dict(a=float(np.load('/etc/hostname').sum()))",
                       "result = dict(a=len(np.zeros(10**10)))", "while True: pass",
                       "result = dict(a=float('nan'))", "result = [1]",
                       "np.ctypeslib.as_array(np.ones(2))\nresult = dict(a=1)",
                       "data['x'][0] = 5\nresult = dict(a=1)"]:
            self.assertEqual(execute(small, source)["status"], "failed", source)
        self.assertEqual(execute(small, "result = dict(a=float(np.fft.rfft(data['y'])[0].real))")
                         ["status"], "ok")

    def test_live_mode_is_off_without_consent(self):
        from agents import live
        with self.assertRaises(live.LiveUnavailable):
            live.ask("hello")
