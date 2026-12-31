# Optical bench interface

The primary user is a scientist adjusting one experiment while watching a detector. A reviewer needs to distinguish theory, simulated evidence and pending verification at a glance.

## Workspace

Open on the apparatus. Workbench pairs a live optical view with the detector on one shared dark surface. Keep settings in the adjacent inspector. Theory and Verification replace the apparatus view while preserving the detector. Design review owns the independent exposure scenarios. Campaigns owns automated runs, their controls and evidence. Leave each experiment's units and budget with its own results.

## Visual rules

Use the warm paper background for tools, white for editable controls and navy for instrument output. Orange marks the primary action and selected workspace. Reserve spectral colours for light and data. Use text as well as colour for every decision. Serif type names the experiment, system sans labels the controls and tabular or monospaced figures show measurements.

Keep prediction and acquisition distinct. A zero-count preview renders model probabilities with square-root display scaling for visibility. It never populates the acquisition buffer. The first hit replaces the preview with actual simulated counts. Never display proof status based on the geometry check alone.

## Interaction

Pause an ongoing manual acquisition when leaving Workbench. Keep Stop accessible during campaigns. Restore editable settings through Manual mode. Keep the main view usable at 320 CSS pixels. Use short press feedback for controls and respect reduced motion. Keep the offline bundle self-contained.
