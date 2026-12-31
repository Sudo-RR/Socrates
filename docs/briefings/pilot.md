# Physical Discovery Lab

## Which experiments should an AI be allowed to run?

A laboratory can execute every command correctly and still waste an afternoon collecting unusable data. Physical Discovery Lab turns the assumptions behind a measurement into checks that an AI-generated plan must pass before the lab commits resources.

### The longer-term goal

An AI scientist could propose a hypothesis, choose a measurement, inspect the result and design a follow-up. The immediate product is the layer that checks each proposal and records what happened.

### From theory to the optical bench

Physlib supplies reusable Lean physics definitions. Our project adds experiment-specific theorems, selects apparatus settings and checks simulated device state. A proposing agent can change its plan. The laboratory owns the measurement objective and spending limit.

### What the prototype demonstrates

In the first trial, the proposed camera would undersample the interference pattern. In the second, illumination exceeds three synthetic device limits. Both consume zero acquisitions. The corrected plan records three simulated frames, totalling 9,130 electrons. An injected alignment shift triggers review.

### What we are seeking

One optics automation team willing to share a de-identified historical workflow and review its failure modes. The first milestone is a retrospective comparison against the lab’s existing checks, with no connection to live controls.

Research prototype • No physical validation, commercial traction or formal verification of the running software is claimed.

## A first pilot that could disprove the thesis

The commercial hypothesis is that a lab operating shared instruments will pay for checks that catch consequential mistakes its current scripts miss, provided the checks cost less to maintain than the time they save.

### Who would use it and who would buy it?

Start with one instrument scientist responsible for repeat optical sweeps. The potential buyer is the facility manager who owns utilization and engineering time. Ask both to identify the last run they repeated, what caused it, and whether the cause was knowable before acquisition.

### Proposed four-week evaluation

Week 1. Agree on one workflow, a read-only export format and failure categories. Ask an independent operator to label usable and unusable runs. Reserve a held-out set before changing the checks.

Week 2. Encode the instrument inventory, calibration assumptions and one measurement constraint. Replay the lab’s current checks as the baseline on the same records.

Week 3. Run both systems blind on the held-out set. Track missed invalid runs, rejected valid runs, missing telemetry, review minutes and engineering time. Report synthetic fault injections separately.

Week 4. Review every disagreement. Estimate net hours saved from confirmed avoidable repeats, less review and maintenance time. Do not extrapolate from synthetic data.

### The investment decision

Proceed to a paid shadow-mode pilot only if the team identifies incremental value, accepts the false-rejection burden and commits an owner. Stop or narrow the product if current scripts perform equally well or critical state is unavailable. Test a second instrument before claiming portability.

The funding case would support instrument integration, independent validation and a reusable verification workflow. Pricing, market size and a funding amount remain open until buyer interviews and pilot costs provide a basis.
