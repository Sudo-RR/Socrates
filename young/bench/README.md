# Young’s virtual bench

From young/bench on Linux with Node 22, Python 3 and stable Rust via rustup:

```sh
rustup target add wasm32-unknown-unknown
npm ci --ignore-scripts
rustc --edition=2021 --test engine.rs -o /tmp/young-tests
/tmp/young-tests
npm run build
node --test campaign.test.mjs
npm test
```

Open young-lab.html offline in a WebGL 2 browser. The generated file embeds Three.js and WebAssembly. The browser test uses a Linux headless Chromium binary. No network calls or API credentials are needed at runtime.

## Demonstration

1. Choose At tolerance. A nominally plausible setup misses the four-pixel bound. Acquisition stays disabled.
2. Choose Ready and start a run. Zoom and rotate the apparatus. The display accumulates 10,000 hits, then compare the bars to the expected pixel counts. Export the JSON before changing any setting.
3. Repeat with one slit and with incoherent illumination. The fringes disappear. These controls share the same normalized envelope because the experiment fixes the detected count. Throughput is not modelled.

## Scope

Rust owns input bounds, the mock geometric checks, slit transmission model, propagation, pixel quadrature, seeded sampling and counts. The UI supplies bounded integer settings, schedules hits and renders data. The evidence panel accepts local JSON observation files up to 1 MB. Both comparison modes use the same geometry gate as the coherent reference. The fixed screen is 30 mm wide at its lower endpoint. The detector readout is one dimensional. Its vertical jitter and the moving wavefronts are schematic. The wavefront speed carries no physical units. Frame rate can limit acquisition speed.

The integer thresholds follow the [handoff](../HANDOFF.md). This educational simulator is independent of the future Rust protocol compiler. It does not execute a verified plan. No Aristotle calls, hardware controls or proof claims.

Switch between 3D bench, Theory and Verification without resetting the detector. Theory compares the selected Rust pixel probabilities with a normalized single-slit control. Verification evaluates the two geometric premises and lists the six pending Aristotle obligations. Its status is static and offline.

## Scientific command centre

Select a theorem in the right panel and choose **Read proof** to inspect its Lean source. The build embeds the theory files. Run `lake build` from young/ to independently check them against the pinned dependencies. The browser displays source and computes numeric premises. It does not invoke Lean, verify imported files or certify the Rust code.

The spacing plot shows the lower-endpoint model across 400–700 nm. The single-slit curve is normalized to its peak. Residuals subtract predicted counts at the current total from the detector bins. Each small plot scales independently. The blue workbench uses false colour across wavelengths. Read wavelength from the control or observation caption. **Load run JSON** previews counts from **Export run** without replacing the active apparatus. A successful import only checks the count format and total.

**Export USD** writes an OpenUSD snapshot of visible triangle meshes in world coordinates, basic display colours and lower-endpoint settings on /Bench. WebGL 2 is required. This is a diagram with exaggerated dimensions. It omits textures, animated effects, proof evidence and executable behaviour. For a topology check after the browser smoke test, use Python with usd-core installed:

```python
from pxr import Usd, UsdGeom
stage = Usd.Stage.Open("/tmp/bench.usda")
assert stage.GetDefaultPrim().GetName() == "Bench"
for prim in stage.Traverse():
    if prim.IsA(UsdGeom.Mesh):
        mesh = UsdGeom.Mesh(prim)
        ok, reason = mesh.ValidateTopology(mesh.GetFaceVertexIndicesAttr().Get(),
                                           mesh.GetFaceVertexCountsAttr().Get(),
                                           len(mesh.GetPointsAttr().Get()))
        assert ok, reason
```

## Studio

Open **Studio** to design a multi-wavelength study. Edit the objective, drag the detector, choose a design cell or paste a four-field agent setup. Click an arrow to disconnect or reconnect that wavelength signal. The matrix surveys inventory even when a path is disconnected. The study can only be sent to the simulator when both links are present and the current campaign compiler accepts the design.

**Save study** retains the editable design. **Review packet** exports prospective Rust inputs and proof requests only. **Simulate campaign** starts the existing virtual rail with the applied objective and setup. The manual Workbench is a separate exploratory instrument. See [study contracts and limitations](STUDIES.md).

## Assembly and solver interchange

Choose **Assembly** in the offline console. [Engineering examples](ASSEMBLY.md) walk through 3D layout, typed signal connections, the Studio bridge, GLB, SPICE and Gmsh exports. Run `npm test` after building. The optional external checks use Gmsh and libngspice separately from the browser.

### Multiphysics
Open **Multiphysics** for the [thermal interferometer study](COUPLED.md), including CAD exchange, solver assumptions, controller playback and the verification boundary.
