# Executable composition

Build the experiment-contract release binary and install ngspice and preCICE as in the Composition workflow. Run python test_composition.py in this directory. The CLI composition.py accepts a JSON object with graph (lab.experiment/1) and parameters (one object per node). The test file provides a complete example.

The scheduler validates the graph using Rust and preflights all parameters before executing any native solver. Constant voltage drives a normalized linear RC response scaled by voltage; constant heater power drives the preCICE body. Temperature probes forward the resulting trace. Every solver runs in a separate temporary working directory. Run as a single CLI process, not a threaded service.

This is feed-forward batch execution of a bounded catalog, not general time-dependent coupling. The RC and thermal branches are independent; arbitrary electrical-to-thermal coupling, material properties, UI integration and feedback remain future work. All outputs are synthetic and unverified. No Aristotle invocation.
