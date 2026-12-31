# Apparatus design

Open **Assembly**. Everything in this workspace is a draft. Models, plots on illustrated instruments and signal lines are schematic. Geometry is drawn using metres internally and edited in whole millimetres. No network access or actuation is involved.

## Optical handoff

1. Select the detector by clicking it in the viewport, assembly tree or signal graph. Move the translation handle with 1, 10 or 50 mm snapping. Alternatively enter X = 1240 mm and apply. Use Fit 3D or Top to frame the assembly.
2. Check the detector centre distance to the mask. It should be 990 mm. Move the detector onto the mask to see envelope overlap. Undo restores the last geometry.
3. Disconnect the detector at its input. Transfer becomes unavailable. Connect the mask output to the detector input to restore it.
4. **Send rail to Studio** transfers the supported three-part optical path and distance. It preserves Studio's objective, detector pitch and mask parameters. Studio checks simulation compatibility separately. No campaign starts automatically.
5. Try adding a lens. The editor can represent it. The Young adapter cannot model it, so transfer is blocked. Additional parts cannot silently disappear from the simulated design.

Signal types currently describe the wavelength parameter (nm) or voltage (V). Connections are directional, inputs have one driver and cycles are unsupported. This is a signal diagram, not a complete optical field or electrical network solver. Dragging a block header changes only its screen position. Geometry, names, parts and wires support undo/redo. Diagram positions, camera, circuit values and the independent plate are outside that history.

## Interchange

**Save assembly** saves the versioned project, diagram coordinates, RC values and independent coupon parameters. **Open** validates the file before replacement. Up to 32 parts and 100 kB. Save before switching templates. Camera and selection are transient. GLB exports part meshes in metres with stable part names, excluding the grid, display links and transform handles. Envelope warnings use catalogue boxes, not exact solid intersections.

**RC filter** uses an ideal 1 V AC drive, series resistor, shunt capacitor and unloaded probe. The signal path represents one fixed topology. Export the SPICE deck for a frequency sweep from 1 Hz to 1 GHz. No browser circuit solve. Values are ohms and picofarads. The scope illustration is static.

**Mounting plate** is an independent four-hole solid. Its local XY outline has a lower-left origin and thickness along +Z. GEO output uses SI metres and OpenCASCADE booleans, with physical groups plate, top and base. Mesh max is a size request, not a convergence guarantee. No material, supports, forces, solver result, fit to another component or structural adequacy claim is included. The plate is separate from the GLB assembly.

## Reproduction

From young/bench, after the normal build:

```sh
node --test assembly.test.mjs
node assembly.cjs
# Optional external integration checks with Python 3 and the indicated dependencies
python mesh-check.py   # gmsh Python module
python spice-check.py  # libngspice shared library with the sharedspice API
```

The optional checks feed only the fixed local templates into external tools. The first checks the solid volume against the drilled prism, named boundary groups and positive tetrahedral quality. The second compares complex output at every frequency with 1/(1 + iωRC). Run without Python optimization so assertions execute.

## Verification boundary

The existing simulator remains unverified. The editor has no authority to certify a proposed experiment. No proof service is called. A future Rust adapter must independently decode and validate topology and dimensions, bind actual device identity to coordinates and units, reject unsupported parts and prove the relevant refinement before relying on a transfer. A model or geometry change requires renewed checks. The existing Young obligations do not cover RC, CAD, mesh generation or external solvers.

The two browser workspaces can be removed independently of saved Young studies. Roll back the Assembly entry point, imports and build includes together. Rebuild the offline file after any change. Evidence replay requires its original build.
