# Probe sandbox threat model

**Adversary.** Probe source written by a template, a language model or a session.
It is treated as hostile.

**Assets.**
- The host filesystem, network, processes and credentials.
- The evaluator's hidden truth, which never reaches this process.
- The parent's memory and time.

**Boundary, in order of strength.**

1. **Kernel.** `probe_worker.isolate()` installs a seccomp allowlist: write, exit,
   memory management, futex, clock, close. Every other syscall kills the process,
   so opening files, creating sockets and forking are all fatal. rlimits: CPU 2 s,
   address space 768 MiB, no file creation, 3 open descriptors, no new processes.
2. **Process.** A fresh `python -I -S -B` with an empty environment except the
   thread caps, cwd `/`, `close_fds`. The parent reads at most 64 KiB of stdout and
   4 KiB of stderr, kills the worker beyond that, and enforces a 10 s wall clock.
3. **Python.** An AST denylist (imports, underscores, classes, try/with and others),
   a small builtin set, read-only input arrays, and an import hook that returns only
   numpy modules already loaded. This is defence in depth, not a boundary.
4. **Output.** `code_explorer.malformed` checks the result's full structure, and
   `proposals` validates each proposal. A failure becomes a failed probe; the
   investigation continues.

**Not covered.**
- Kernel or libseccomp bugs.
- Side channels.
- Native-code bugs in numpy reachable through the allowed syscalls.
- Denial of service inside the limits.
- Hosts without libseccomp, where the worker fails closed.

The tests exercise selected attacks, not a complete security assessment. Before
running code from arbitrary external agents, add a disposable environment with
dropped credentials, no network namespace and a minimal filesystem.
