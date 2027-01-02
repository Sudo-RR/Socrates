# Session-authored probe: is there any signal above the dark level, and where
# do these pixels sit relative to the single-slit envelope zeros?
x, y, dark = data["x"], data["y"], data["dark"]
m = data["meta"]
scale = m["wavelength_nm"]*m["distance_mm"]
zero = scale/m["slit_um"]            # first envelope zero, micrometres
period = scale/m["separation_um"]    # two-slit fringe period, micrometres
read = 2.0
dmean = float(np.mean(dark)) if len(dark) else 0.0
dsd = float(np.std(dark)) if len(dark) > 1 else read
# Dark frames were taken at an unknown exposure; report the scan's own floor instead.
floor = float(np.min(y))
excess = y - floor
noise = float(np.sqrt(max(float(np.mean(y)), 0.0) + read*read))
order = np.abs(x)/zero
near_zero = float(np.mean(np.abs(order - np.round(order)) < 0.1))
snr = float(np.max(excess)/noise) if noise > 0 else 0.0
result = dict(
    observables=dict(dark_mean_adu=dmean, dark_sd_adu=dsd, scan_mean_adu=float(np.mean(y)),
                     scan_max_excess_adu=float(np.max(excess)), peak_snr=snr,
                     envelope_zero_um=float(zero), fringe_period_um=float(period),
                     fraction_pixels_near_envelope_zero=near_zero,
                     dark_exceeds_declared_by=float(dmean/max(read, 1.0))),
    proposals=[])
