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
