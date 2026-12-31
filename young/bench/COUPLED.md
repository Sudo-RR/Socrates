# Thermal interferometer

Can a heater move a mirror enough to modulate the detector signal? Open Multiphysics in the built lab. Start with the default study, scrub through the trace, then isolate one arm. Motion should persist while interference disappears. Restore both arms and rotate the relative polarisation to 90 degrees for a second null control. Compare the CSV traces at identical times.

## Five linked capabilities

1. Change the support profile, flange and bore. Round uses a revolved section and square uses extrusion. The external bridge fuses the flange and subtracts a through hole. Dimensions are in mm. The browser triangulation is for inspection.
2. Inspect the axial thermal mesh. The model solves a lumped heat balance with conduction, distributed loss, fixed base and heated tip. Implicit Euler gives the transient. Integrating thermal strain gives free expansion. Compare the three steady meshes. Tip agreement alone says nothing about time resolution or transverse gradients.
3. Sequence up to eight equal-duration controller stages. Compare PI with relay control and inspect the trip latch. A trip is a simulated event. There is no instrument connection.
4. Mirror displacement x contributes 4πx/λ round-trip phase. Relative linear polarisation scales the interference term by cos θ. A lens maps two rectangular pupils onto the far-field detector. Check sampling warnings before interpreting phase. A single intensity sample cannot determine absolute displacement.
5. Export the review request. Each claim binds build, statement, inputs and upstream keys. Change only the optics and compare keys against the baseline. G1 through C1 should remain stable. Keys identify requests and confer no authority.

## Reproduce

Run npm ci, sh build.sh and npm test in this directory with Rust wasm32-unknown-unknown installed. Run node --test *.test.mjs for numerical and dependency checks. From young run lake build Young followed by lake env lean bench/Interferometer.lean.

Install the gmsh Python package and its system GLU dependency. Save the project as interferometer.json and run the following in a fresh directory with the bridge script.

    python step-bridge.py interferometer.json --export support.step
    python step-bridge.py support.step

Inspect the imported volume against the analytic value. STEP inspection does not reconstruct editable design history.

## Proposed Aristotle interface

These signatures describe future Rust responsibilities. Types stand for checked domain records. No implementation or proof is provided by these signatures.

```rust
trait Study {
    fn geometry(spec: DimensionsMm) -> Result<Section, Reject>; // G1
    fn step(s: &Section, t: &Field, q: MilliWatts, dt: Millis) -> Result<Field, Reject>; // T1
    fn expansion(s: &Section, t: &Field) -> Result<NanometreInterval, Reject>; // T2
    fn control(p: &Program, state: State, sample: MilliKelvin) -> Result<(State, MilliWatts), Reject>; // C1
    fn detector(o: &Optics, x: NanometreInterval) -> Result<FrameBounds, Reject>; // O1
    fn assess(plan: &Plan, trace: &[Sample]) -> Result<Assessment, Reject>; // A1
}
```

Require checked arithmetic and outward rounding. Reject invalid dimensions, unresolved numerical bounds and stale or missing samples. Test the exact wall limit and one unit below it, zero time step, zero heat at equilibrium, trip followed by restart demand, blocked arm, and interrupted acquisition. A1 must bind the complete ordered trace, units, objective and sampling policy before any inference. The current request binds design inputs only.

Interferometer.lean contains conditional mathematical claims. Linking them to machine arithmetic, composing the transitions, bounding discretisation error and validating the model against independent measurements are open tasks. Keep this study separate from the Young handoff.
