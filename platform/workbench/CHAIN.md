# RC to optical readout

Open Experiment and keep the source and RC response. Add rms_heater, scheduled_body, expanding_mirror and fringe_detector in that order. Set resistance to 5 Ω, expansion to 1e-6 m/K and wavelength to 532 nm. Run with ngspice and preCICE installed. Export the plan and the traces for replay.

The RC output is an ideal buffered voltage. Squared voltage is integrated in each tenth of a second for the heater. An insulated 10 J/K body drives linear expansion and ideal equal-arm Michelson intensity. No back-action is modelled. Power limits apply to interval means. The Rust contract checks port quantities and wiring. Python checks waveform availability and computes the transfers. Drop the new blocks to use earlier versions.
