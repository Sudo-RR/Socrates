# A verification case study for Harmonic

## Can a lab reject the wrong experiment for the right reason?

An AI proposes a double-slit experiment. The geometry is legal, the detector is online, and the program runs. But the camera samples each fringe only 1.33 times. The lab could return a convincing image that cannot support the intended measurement.

### The longer-term goal

An AI scientist should be able to investigate a surprising observation by choosing a follow-up measurement. The first engineering question is whether the lab can enforce the same scientific constraints when that agent changes its plan.

### The opportunity for Aristotle

Physical Discovery Lab is an independent experimental software layer built on Lean and Physlib. We want to test whether Aristotle can connect a precise mathematical condition to the Rust decision that admits or rejects an experiment. A reviewer should be able to follow that decision back to the scientific assumption it depends on.

### One property worth reviewing together

For every geometry the compiler accepts, every point in its tolerance intervals must provide at least four pixels per fringe and five periods across the detector. A compiler that rejects everything would satisfy that statement. We therefore also require acceptance of every admissible design in the declared domain.

### What exists today

The Lean build checks the conditional optical results. A Rust/WebAssembly simulator and JavaScript reference policies run the demonstration. A fixed-objective interface accepts revised proposals. The reference rejects two invalid attempts before acquisition, then accepts a corrected sweep.

### The request

Could a Harmonic formal methods engineer spend 30 minutes reviewing one Rust-to-Lean obligation, V8? We want to agree on the evidence needed for a defensible result and identify any translation step that needs a separate checker.

This is a proposed evaluation. Aristotle has not run on these inputs. Physlib is an upstream dependency. Neither organization is presented as a partner or endorser.

## The experiment we propose to Harmonic

The narrowest useful result is a replayable proof connecting the accepted design to Young.robust_design. The existing Lean theorem and executable reference let reviewers challenge the specification before trusting a proof.

### 01   Freeze the scientific contract

Let F = λL/d be the stipulated paraxial fringe spacing. The detector pitch is p and its width is W. In nm, mm and µm the products below have matching units. Require positive, ordered intervals and enforce both worst-case inequalities.

4 p_max d_max ≤ λ_min L_min     and     5 λ_max L_max ≤ W_min d_min

The Lean result transports these bounds to continuous parameter variation. It assumes the optical law. The four-pixel and five-period thresholds are design choices. Neither guarantees visibility.

### 02   Challenge the executable boundary

Ask Aristotle to implement or verify the Rust compiler against the frozen contract. Exercise exact equality, reversed intervals, zero pitch and maximal input values. Keep the independent test suite out of the verification request. Mutate a bound and check that the argument or tests fail.

### 03   Define success before running

Require a source revision, formal statement, assumptions, proof artifact and replay command. The evidence must connect returned Rust values to the actual Lean hypotheses. If the tool proves only an intermediate model, record exactly which translation remains trusted. A counterexample with a reproducible failing input is also a useful result.

### Where the work could go next

Only after the design review, extend to live exposure authorization and spending invariants across successive operations. The full scheduler, simulation fidelity and physical instrument behavior remain separate verification problems.
