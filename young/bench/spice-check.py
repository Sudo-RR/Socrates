"""Optional integration check for the fixed RC template. Requires libngspice."""
import ctypes as c
import ctypes.util
import math
import subprocess


class Complex(c.Structure):
    _fields_ = [('real', c.c_double), ('imag', c.c_double)]


class Vector(c.Structure):
    _fields_ = [('name', c.c_char_p), ('type', c.c_int), ('flags', c.c_short),
                ('real', c.POINTER(c.c_double)), ('complex', c.POINTER(Complex)),
                ('length', c.c_int)]


source = """import {netlist,template} from './assembly.mjs'
console.log(netlist(template(true),1000,2200))"""
lines = subprocess.check_output(['node', '--input-type=module', '-e', source]).strip().splitlines()
spice = c.CDLL(ctypes.util.find_library('ngspice') or 'libngspice.so.0')
spice.ngGet_Vec_Info.restype = c.POINTER(Vector)
spice.ngGet_Vec_Info.argtypes = [c.c_char_p]
assert spice.ngSpice_Init(None, None, None, None, None, None, None) == 0
assert spice.ngSpice_Circ((c.c_char_p * (len(lines)+1))(*lines,None)) == 0
assert spice.ngSpice_Command(b'run') == 0
freq = spice.ngGet_Vec_Info(b'frequency').contents
frequencies = [freq.complex[i].real if freq.complex else freq.real[i] for i in range(freq.length)]
out = spice.ngGet_Vec_Info(b'vout').contents
assert out.length == len(frequencies) and out.length > 400
errors = []
for i in range(out.length):
    f = frequencies[i]
    v = complex(out.complex[i].real, out.complex[i].imag)
    errors.append(abs(v - 1/(1 + 2j*math.pi*f*1000*2200e-12)))
assert max(errors) < 1e-8
print(f'{out.length} frequency samples, maximum complex error {max(errors):.2e}')
