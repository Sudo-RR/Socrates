"""Linux-only probe process. Trusted modules load first, then seccomp locks it.

After isolate() the process may only write to its open descriptors, manage
memory, and exit: no files, sockets, processes or signals. The AST check is
defence in depth only; the kernel filter is the boundary.
"""
import ast
import ctypes
import json
import math
import os
import resource
import sys

ALLOWED_SYSCALLS = (b"write", b"exit_group", b"exit", b"brk", b"munmap", b"mremap", b"mmap",
                    b"futex", b"rt_sigreturn", b"clock_gettime", b"close")


def isolate():
    lib = ctypes.CDLL("libseccomp.so.2")
    for key, limit in [(resource.RLIMIT_CPU, 2), (resource.RLIMIT_AS, 768 << 20),
                       (resource.RLIMIT_FSIZE, 0), (resource.RLIMIT_CORE, 0),
                       (resource.RLIMIT_NOFILE, 3), (resource.RLIMIT_NPROC, 0)]:
        resource.setrlimit(key, (limit, limit))
    lib.seccomp_init.restype = ctypes.c_void_p
    ctx = ctypes.c_void_p(lib.seccomp_init(0))  # kill the process on anything else
    if not ctx:
        raise RuntimeError("seccomp unavailable")
    for name in ALLOWED_SYSCALLS:
        number = lib.seccomp_syscall_resolve_name(name)
        if number < 0 or lib.seccomp_rule_add(ctx, 0x7fff0000, number, 0):
            raise RuntimeError("incomplete sandbox")
    if lib.seccomp_load(ctx):
        raise RuntimeError("seccomp failed")


def _numpy_import(name, globals=None, locals=None, fromlist=(), level=0):
    # numpy's C code imports through the caller's builtins; allow only loaded numpy modules.
    if level or name.split(".")[0] != "numpy" or name not in sys.modules:
        raise ImportError(name)
    return __import__(name, globals, locals, fromlist, level)


FORBIDDEN = (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.AsyncFunctionDef,
             ast.Await, ast.Yield, ast.YieldFrom, ast.ClassDef, ast.Try, ast.With, ast.Delete)
BUILTINS = dict(abs=abs, min=min, max=max, sum=sum, len=len, range=range, round=round,
                sorted=sorted, enumerate=enumerate, zip=zip, float=float, int=int, bool=bool,
                list=list, dict=dict, tuple=tuple, any=any, all=all, isinstance=isinstance,
                ValueError=ValueError, map=map, reversed=reversed, print=lambda *a, **k: None, __import__=_numpy_import)


def check_source(source):
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, FORBIDDEN):
            raise ValueError(f"forbidden syntax {type(node).__name__}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise ValueError("private attribute")
        if isinstance(node, ast.Name) and node.id.startswith("_"):
            raise ValueError("private name")
    return compile(tree, "<probe>", "exec")


def finite(value, depth=0):
    if depth > 4:
        return False
    if type(value) in (int, float):
        return math.isfinite(value)
    if type(value) in (str, bool) or value is None:
        return True
    if type(value) in (list, tuple):
        return len(value) <= 64 and all(finite(v, depth+1) for v in value)
    if type(value) is dict:
        return len(value) <= 64 and all(type(k) is str and finite(v, depth+1)
                                        for k, v in value.items())
    return False


def run(request, np):
    code = check_source(request["source"])
    data = dict(request["data"])
    for key in ("x", "y", "dark"):
        data[key] = np.asarray(data.get(key, []), dtype=float)
        data[key].setflags(write=False)
    isolate()
    scope = dict(__builtins__=BUILTINS, np=np, math=math, data=data)
    exec(code, scope)
    result = scope.get("result")
    if type(result) is not dict or not finite(result):
        raise ValueError("result must be a small finite dict")
    answer = json.dumps(result, allow_nan=False)
    if len(answer) > 16384:
        raise ValueError("output")
    return answer


if __name__ == "__main__":
    try:
        sys.path.insert(0, sys.argv[1])
        import numpy
        import numpy.fft  # noqa: F401
        import numpy.linalg  # noqa: F401
        import numpy.polynomial  # noqa: F401
        import numpy.random  # noqa: F401
        # Load lazily imported code paths before the filter forbids file access.
        numpy.fft.rfft(numpy.ones(8))
        numpy.polyfit([0., 1., 2.], [0., 1., 4.], 2)
        numpy.random.default_rng(0).normal(size=2)
        v = numpy.linspace(0., 1., 16)
        for warm in (numpy.median, numpy.std, numpy.var, numpy.nanmean, numpy.cumsum, numpy.diff,
                     numpy.gradient, numpy.unique, numpy.sort, numpy.argsort, numpy.trapezoid):
            warm(v)
        numpy.percentile(v, 25), numpy.quantile(v, .5), numpy.partition(v, 3)
        numpy.interp(.5, v, v), numpy.convolve(v, v), numpy.correlate(v, v, "full")
        numpy.histogram(v, 4), numpy.searchsorted(v, .5), numpy.linalg.lstsq(numpy.eye(3), v[:3])
        numpy.clip(v, 0, 1), numpy.where(v > .5), numpy.fft.fft(v), numpy.fft.fftfreq(16)
        request = json.loads(sys.stdin.buffer.read(1 << 20))
        print(run(request, numpy), flush=True)
        os._exit(0)
    except BaseException as error:  # noqa: BLE001
        print(type(error).__name__, str(error)[:200], file=sys.stderr, flush=True)
        os._exit(1)
