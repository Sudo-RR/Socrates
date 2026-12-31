# Assurance boundary

Run from young with the pinned Physlib dependencies installed.

    lake build Young
    python3 protocol_cases.py > ProtocolCases.lean
    lake env lean ProtocolCases.lean

Young.Protocol models the stage-one compiler with natural numbers. The accepted and rejected theorems characterize its outputs for all inputs, including values outside the allowed range. The exact ordered commands retain both tolerance endpoints. The compiled_period theorem transfers acceptance to the continuous Physlib wavelength model through Young.robust_design. The productsFit lemma bounds the widened products for validated operands.

CI checks the same numerical cases used by the independent Rust acceptance harness. Agreement on cases is a regression test. No refinement proof relates Rust or its machine arithmetic to this specification yet. Natural-number remainder is total in Lean. Rust must still establish its nonzero divisor and evaluation order. Selection, execution, orchestration, physical accuracy and hardware safety remain outside this proof. Existing plans need no migration.
