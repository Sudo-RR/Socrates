// Comparisons are conditional on a shared physical setup and pixel grid.
export function rms(a, b) {
  if (
    !Array.isArray(a) ||
    !Array.isArray(b) ||
    !a.length ||
    a.length !== b.length ||
    ![...a, ...b].every(Number.isFinite)
  )
    throw Error("Incompatible detector arrays");
  return Math.sqrt(
    a.reduce((sum, v, i) => sum + (v - b[i]) ** 2, 0) / a.length,
  );
}
export function rank(grid, rival) {
  if (![1, 2, 3].includes(rival)) throw Error("Unknown rival");
  const rows = [];
  for (let i = 0; i < grid.length; i += 4) {
    const a = grid[i],
      b = grid[i + rival];
    if (JSON.stringify(a.setup) !== JSON.stringify(b.setup))
      throw Error("Setup mismatch");
    const valid = [a, b].every((c) => c.decision.status === "admissible");
    rows.push({ a, b, score: valid ? rms(a.prediction, b.prediction) : null });
  }
  return rows.sort((a, b) => (b.score ?? -1) - (a.score ?? -1));
}
export function assess(models, observation, tolerance) {
  if (!observation)
    return { result: "Inconclusive · no observation", errors: [] };
  if (!Number.isFinite(tolerance) || tolerance < 0)
    throw Error("Invalid tolerance");
  const errors = models.map((m) => rms(m.prediction, observation));
  const survivors = errors.flatMap((e, i) => (e <= tolerance ? [i] : []));
  return {
    errors,
    result:
      survivors.length === 0
        ? "All tested models rejected"
        : survivors.length === 1
          ? "Only model " + survivors[0] + " within tolerance"
          : "Inconclusive · multiple models within tolerance",
  };
}
