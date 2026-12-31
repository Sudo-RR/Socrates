// Sketch constraints and design outputs. Dimensions in mm, lengths along +X.
export const geometry = {
  profile: ["Section", ["Round", "Square"]],
  length: ["Overall length · mm", 30, 300, 1],
  diameter: ["Body width · mm", 12, 60, 1],
  bore: ["Through bore · mm", 2, 40, 1],
  flange: ["Flange width · mm", 16, 100, 1],
  shoulder: ["Flange length · mm", 3, 20, 1],
};
export const blank = {
  profile: "Round",
  length: 120,
  diameter: 24,
  bore: 12,
  flange: 42,
  shoulder: 10,
};
export function check(fields, d) {
  for (const [key, [label, min, max, step]] of Object.entries(fields)) {
    const x = d[key];
    if (
      Array.isArray(min)
        ? !min.includes(x)
        : !Number.isFinite(x) ||
          x < min ||
          x > max ||
          Math.abs((x - min) / step - Math.round((x - min) / step)) > 1e-7
    )
      throw Error("Invalid " + label);
  }
}
export function solid(d) {
  check(geometry, d);
  const {
    length: L,
    diameter: D,
    bore: B,
    flange: F,
    shoulder: S,
    profile,
  } = d;
  if (D - B < 4) throw Error("Minimum radial wall is 2 mm");
  if (F - D < 4) throw Error("Flange must extend at least 2 mm per side");
  const area = (x) =>
    (profile === "Round" ? Math.PI / 4 : 1) * x * x - (Math.PI * B * B) / 4;
  const volume = area(F) * S + area(D) * (L - S);
  const section = [
    [0, B / 2],
    [L, B / 2],
    [L, D / 2],
    [S, D / 2],
    [S, F / 2],
    [0, F / 2],
    [0, B / 2],
  ];
  const features = [
    profile === "Round" ? "Revolve 360°" : "Extrude square",
    "Union flange",
    "Subtract axial bore",
  ];
  return {
    volume,
    section,
    features,
    segments: [
      { length: S / 1000, area: area(F) * 1e-6 },
      { length: (L - S) / 1000, area: area(D) * 1e-6 },
    ],
  };
}
