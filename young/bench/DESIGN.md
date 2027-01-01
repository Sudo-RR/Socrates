# Optical bench interface

The primary user is a scientist adjusting one experiment while watching a detector. A reviewer needs to distinguish theory, simulated evidence and pending verification at a glance.

## Workspace

Open on the apparatus. Workbench pairs a live optical view with the detector on one shared dark surface. Keep settings in the adjacent inspector. Theory and Verification replace the apparatus view while preserving the detector. Design review owns the independent exposure scenarios. Campaigns owns automated runs, their controls and evidence. Leave each experiment's units and budget with its own results.

## Visual rules

Use navy panels with a blue selection accent. Keep the apparatus on the left and the proof inspector on the right. Use a labelled blue false-colour display for the workbench at every wavelength. Keep the expected curve amber and the count bars cyan. Use embedded IBM Plex Sans for the interface and Plex Mono for measurements, source and logs. Label every decision in text and use tabular figures for measurements.

Keep prediction and acquisition distinct. A zero-count preview renders model probabilities with square-root display scaling for visibility. It never populates the acquisition buffer. The first hit replaces the preview with actual simulated counts. Never display proof status based on the geometry check alone.

## Interaction

Pause an ongoing manual acquisition when leaving Workbench. Keep Stop accessible during campaigns. Restore editable settings through Manual mode. Keep the main view usable at 320 CSS pixels. Use short press feedback for controls and respect reduced motion. Keep the offline bundle self-contained.

## Experiment pack

Keep the question, case selection, physical setup and predicted signal in one
continuous view. Explain the changed assumption before its consequences.
Use plain language for shared assumptions, what the proof establishes and how
a measurement could challenge the prediction. Show the requested settings
and the reason whenever a signal is withheld. Keep the raw settings in a
disclosure and the proof source in the optional tools. On narrow screens,
put the explanation immediately after the case selector.
