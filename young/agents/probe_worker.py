"""Linux-only subprocess. Load trusted dependencies before installing seccomp."""
import ast
import ctypes
import json
import math
import os
import resource
import sys


def isolate():
    lib = ctypes.CDLL("libseccomp.so.2")
    for key, limit in [(resource.RLIMIT_CPU, 1), (resource.RLIMIT_AS, 96 << 20),
                       (resource.RLIMIT_FSIZE, 0), (resource.RLIMIT_CORE, 0),
                       (resource.RLIMIT_NOFILE, 3)]:
        resource.setrlimit(key, (limit, limit))
    lib.seccomp_init.restype = ctypes.c_void_p
    ctx = ctypes.c_void_p(lib.seccomp_init(0))  # kill on anything not allowed
    if not ctx:
        raise RuntimeError("seccomp unavailable")
    for name in (b"write", b"exit_group", b"exit", b"brk", b"munmap", b"mremap",
                 b"mmap", b"futex", b"rt_sigreturn", b"clock_gettime", b"close"):
        number = lib.seccomp_syscall_resolve_name(name)
        if number < 0 or lib.seccomp_rule_add(ctx, 0x7fff0000, number, 0):
            raise RuntimeError("incomplete sandbox")
    if lib.seccomp_load(ctx):
        raise RuntimeError("seccomp failed")


def run(request):
    isolate()
    allowed = (ast.Module, ast.Assign, ast.Name, ast.Load, ast.Store, ast.Constant,
               ast.List, ast.ListComp, ast.GeneratorExp, ast.comprehension, ast.Call,
               ast.BinOp, ast.UnaryOp, ast.USub, ast.Add, ast.Sub, ast.Mult, ast.Div,
               ast.Subscript, ast.Dict, ast.For, ast.Expr)
    tree = ast.parse(request["source"])
    functions = dict(sin=math.sin, cos=math.cos, range=range, len=len, sum=sum,
                     max=max, min=min, abs=abs, sqrt=math.sqrt)
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise ValueError("syntax")
        if isinstance(node, ast.Name) and node.id.startswith("_"):
            raise ValueError("private name")
        if isinstance(node, ast.Call) and (not isinstance(node.func, ast.Name)
                                          or node.func.id not in functions):
            raise ValueError("call")
    scope = dict(functions, __builtins__={}, y=tuple(request["y"]))
    exec(compile(tree, "<probe>", "exec"), scope)
    answer = json.dumps(scope["result"], allow_nan=False)
    if len(answer) > 4096:
        raise ValueError("output")
    return answer


if __name__ == "__main__":
    try:
        print(run(json.loads(sys.stdin.buffer.read(65536))), flush=True)
        os._exit(0)
    except BaseException as error:
        print(type(error).__name__, file=sys.stderr)
        os._exit(1)
