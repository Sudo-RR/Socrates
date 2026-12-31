# Local engineering workbench

The lab runs on a single user's Linux machine. Signal projects use the lab-sim release binary. CAD and field studies run in separate Python processes. No hardware calls or proof authority.

## Launch

Use Ubuntu 24.04 x86-64 with stable Rust, Python 3, venv and the packages below. Inspect the [CI installation](../../.github/workflows/workbench.yml) before enabling the third-party CSC Elmer PPA. Solver packages are optional for signal editing. Install libglu1-mesa for Gmsh, calculix-ccx for tension and elmerfem-csc for heat. From the repository root run

    python3 -m venv .venv
    . .venv/bin/activate
    pip install gmsh vtk numpy
    cargo build --release --manifest-path platform/sim/Cargo.toml
    python platform/workbench/server.py

Open http://127.0.0.1:8731 in a browser on the same machine. Keep the server private. Use trusted local designs. Resource limits and timeouts do not provide process isolation against hostile files. The service handles one request at a time.

## Signals

Select New, add supply and rc from the live Rust catalog, select supply1 as the drive and run. Click either node to switch traces. Add gain and change the drive to compare. Cycles need at least one stateful component. The editor saves [lab.sim/1](../sim/README.md). Switching modes retains in-memory designs. Save before changing examples or leaving the page.

## Solid mechanics and heat

1. Start with the 100 × 20 × 20 mm bar. Inputs are in metres. Add a cylinder to cut a through hole. Edit the ordered list of boxes, spheres and Z-axis cylinders using union, cut or intersection. Each step must leave one solid.
2. Mesh runs OpenCASCADE via Gmsh, exporting STEP and first-order tetrahedra in MSH. The mesh view colours the surface by x coordinate. Reduce mesh size to compare resolutions. Curved surfaces are approximated.
3. The two preset solves require flat faces at both x extrema. They use the same geometry independently. Elmer solves steady conduction with k = 45 W/(m K), 300 and 350 K ends and insulated sides. CalculiX uses E = 210 GPa and Poisson ratio 0.3 with the minimum-x face clamped. A total of 100 N is divided equally among maximum-x nodes. This is mesh-dependent loading, not uniform traction.
4. Rotate the VTK-extracted exterior and toggle edges. Colours are face averages over the nodal range. Download field.vtu for full-volume analysis in ParaView. Ux_m means axial displacement in metres on the original geometry.

Run python test_worker.py mesh elastic thermal from this folder for the bar checks. These compare the heat field with a linear profile and mean end displacement with a slender-bar estimate (12% tolerance for the constrained coarse model). The cut-volume test uses a cylindrical subtraction. The browser test also exercises the Rust executable.

External dependencies stay separate. [Gmsh](https://gmsh.info/), [Elmer](https://github.com/ElmerCSC/elmerfem), [CalculiX](https://www.calculix.de/) and [VTK](https://vtk.org/) are installed by the operator. This prototype has no general sketch constraint solver, arbitrary boundary editor, cross-solver time coupling, hardware authorisation or certified error bounds.

## Solver studies

Open **Solver studies** in the local workbench. Change the parameter and run. Export study saves the sampled JSON trace with engine, input and units. Install only the engines you need. See [native CI recipes](../../.github/workflows/engines.yml) for Ubuntu 24.04 and run python test_engines.py followed by one or more of the case names below. Use a writable temporary filesystem that permits local executable code for the OpenModelica cases. Missing software produces an error, never a substitute result.

| Case | Local requirements | Scope |
| --- | --- | --- |
| modelica | OpenModelica omc and build toolchain | Compile a first-order 1 V step, simulate one second |
| ngspice | ngspice | Transient with 1 kΩ, C = τ/R and initially uncharged capacitor |
| fmi | omc, compiler and pip install fmpy | Generate a local FMI 2.0 CS unit from the same ODE and run with FMPy |
| meep | conda-forge pymeep | 1D Ex Gaussian pulse through uniform dielectric, normalised units |
| foam | OpenFOAM with blockMesh and icoFoam | 400 cells, kinematic viscosity 0.001 m²/s, 0.1 s cavity transient |
| precice | preCICE 3, C++17 compiler and pkg-config | Two serial-explicit participants, one contact vertex, 10 J/K body |

For a separate Meep environment set LAB_MEEP_PYTHON to its absolute Python executable before starting server.py. Compile the two-role preCICE executable from this directory before launching the workbench.

    g++ -std=c++17 exchange.cpp -o exchange $(pkg-config --cflags --libs libprecice)

The three RC profiles report peak deviation from 1 − exp(−t/τ) on each engine's own time grid. The preCICE test checks ΔT = Pt/C. The cavity and wave checks are smoke tests. They do not establish discretisation error. The examples exchange no user-supplied code, arbitrary case files or external FMUs. They are fixed templates in local workers, independent of the Rust signal graph. There is no cross-engine feedback between the CFD and FEM studies.

### OpenUSD

Install usd-core in the workbench Python environment. Mesh and both FEM results then include part.usda. The static exterior mesh uses metres, Z up, display colours and a vertex fieldValue primvar. The prim's custom data records the field name and unverified status. Use field.vtu for interior tetrahedra. Run python test_scene.py for the OpenUSD round trip.

## Phase 1 and 2 review walkthrough

All runs here produce synthetic, unverified data. Build both Rust binaries with the launch command above. Install ngspice for the circuit and RC experiments. Thermal composition also requires the compiled preCICE participant described above.

1. In Signals choose Optical feedback. Run and select sensor, motion and controller. An ideal equal-arm interferometer senses thermal expansion. The photoreceiver changes the drive at the next held interval. This scalar model uses a sampled controller. Changing the sample interval also changes the controller.
2. Choose RC circuit and open Sweep. Vary source V over 4, 5, 6 and observe filter with a 3.16 V target and 0.01 V tolerance. Only 5 V should pass. Export evidence. The final value uses half the specified time step. The table shows differences and adjacent secants. This is finite grid search. Differences do not bound numerical error.
3. In Solids choose the original bar. Set the load and Young modulus and run CalculiX. Compare finer mesh reruns at two thirds of the element size and compares the extrema. It leaves the original VTU visible. End groups are planar x extrema. Elmer uses the two end temperatures, conductivity, iterative tolerance and iteration cap. Neither comparison certifies convergence.
4. In Circuit lab edit V, R and C terminals by net number. Dots denote connections. Acquire the default waveform and check the endpoint near 0.632 V. Export the generated deck and samples. The scope is virtual.
5. In Experiment run the default source and RC response. Expect about 4.908 V. Insert a resistive heater, thermal body and temperature probe for a second branch. Export the plan, clear it and import it. Run to check the Rust contract, dispatch dependencies and export traces alongside the plan. For a pulsed experiment start with an empty plan and insert voltage_schedule, scheduled_heater, scheduled_body and temperature_probe in order. Expect 5 J and a 0.5 K rise.
6. Drag signal blocks, move the inspector and store a named copy in Projects. These copies use browser storage on this origin. Save project exports just the signal or solid model. Circuit acquisitions, experiment plans and sweep evidence have separate exports.

The experiment editor supports the current composition registry. Solids, signal feedback and custom circuit networks retain separate formats and cannot yet be wired as arbitrary native solver participants. Layout controls swap or hide side panels. Solid editing uses feature parameters and a rotatable, zoomable result surface. No instrument drivers, proof submission or physical validation are involved.

### Circuit to thermal body

In Circuit lab add a 5 Ω resistor between net 1 and ground, set the existing voltage source to 5 V, probe net 1 for one second, acquire and choose Heat grounded load. With preCICE installed expect 0.5 K. Only the selected grounded resistor contributes. The transfer integrates squared piecewise linear voltage over ten intervals, holding the first sample back to zero. A 5 Ω equivalent heater reproduces the interval energies. The circuit receives no thermal feedback. Export includes the original deck and equivalent plan. Existing acquisitions remain usable independently if this adapter is removed.

### Adaptive sweeps

Choose Bisection in Sweep and give two distinct endpoints. For the RC example try source voltages 4 and 6, filter target 3.3 and tolerance 0.001. The solver uses the refined response to choose the next midpoint, stopping at the target band, a missing bracket, machine precision or 16 candidates. Evidence stores evaluation order separately from sorted sensitivities. Use continuous responses for root finding. A jump can straddle the target without ever reaching it. Existing plans default to fixed grids. Remove the method field to replay a fixed grid on older versions.

### Sketch extrusion

Start a new solid and choose + extrusion. Drag XY corners with millimetre snapping or edit their local coordinates in metres in the inspector. Click empty space to append, then set height and mesh. A single simple polygon with 3–48 corners extrudes along positive Z. Use subsequent Boolean cuts for holes. The worker rejects crossings, collinear corners and very short edges. Existing primitives are unchanged. Older workers require removing extrusion features or consuming the exported STEP instead.

### Temperature feedback

After acquiring the 5 V, 5 Ω grounded load above, enter 0.02 per kelvin and heat the load. Expect about 0.497525 K. Each iteration reruns ngspice and preCICE with one effective resistance for the entire second. The update multiplies cold resistance by one plus the coefficient times the trapezoidal mean temperature rise. A residual relative to cold resistance above 1e-7 after eight solves fails the run. This is a mean-temperature approximation, unsuitable for resolving fast resistance changes. Leave the field blank for the original one-way transfer.

### Two-parameter target search

In Sweep select Two parameters. For the default RC project use source V of 4, 5 and filter ohm of 900, 1000. Probe filter with target 3.357 V and tolerance 0.01 V. The best sampled pair is 5 V and 900 Ω. Apply closest edits both parameters. Each slope varies the first setting at fixed second setting. The search evaluates every supplied combination within a shared 16-pair and 500,000-sample budget. It makes no claim of global optimality. Single-axis grids and bisection retain the old format.

### Assemblies and spacing constraints

In Solids use Duplicate body or Attach part with a saved single-body part JSON. The project embeds a snapshot of each added feature list. The first body remains editable. Each following body aligns the two transverse bounding-box centres to the preceding body and sets the positive-axis face gap in metres. The solver recomputes placements on each mesh. Gaps below 10 µm and intersecting bounding boxes are rejected, including some physically disjoint shapes. Supports up to eight bodies. Mesh and export only. Attached parts use the base mesh size. Their material settings do not transfer. Detach the added bodies before using single-body solvers or older editors.

### Testing a sampled hypothesis

Before evaluating a sweep, choose a prediction about the output as the first parameter increases. Adjacent sorted samples must increase or decrease by more than the absolute margin in output units, or stay within that margin for the constant option. Two-parameter studies hold the second setting fixed for each comparison. For bisection, only the sampled points count.

The report compares increments at both time steps. A failing interval at both resolutions contradicts the claim. Otherwise any disagreement is inconclusive. Support requires agreement on every interval. Export evidence for all increments, inputs and resolutions. These deterministic checks cannot establish a law between samples, statistical significance, experimental truth or formal verification. Choose No hypothesis for the previous workflow.

## Adaptive discovery

With the [heated mirror dependencies](MIRROR.md) and both release binaries installed, start the workbench, open Discovery and select Run discovery. See [the inference protocol](DISCOVERY.md) for assumptions, evidence and failure cases.
