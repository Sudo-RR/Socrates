// Standalone four-hole coupon. All CAD inputs in mm. GEO outputs metres.
export function plate({ length, width, thickness, diameter, edge, mesh }) {
  for (const [value, min, max] of [
    [length, 40, 500],
    [width, 40, 500],
    [thickness, 2, 40],
    [diameter, 2, 30],
    [edge, 2, 80],
    [mesh, 1, 20],
  ]) {
    if (!Number.isInteger(value) || value < min || value > max)
      throw Error("Use integer dimensions within the displayed limits");
  }
  if (2 * edge <= diameter || 2 * edge + diameter >= Math.min(length, width))
    throw Error("Holes overlap or break through a plate edge");
  const holes = [edge, length - edge].flatMap((x) =>
    [edge, width - edge].map((y) => [x, y]),
  );
  const volume = (length * width - Math.PI * diameter ** 2) * thickness;
  const lines = [
    "// Independent mounting plate in metres",
    'SetFactory("OpenCASCADE");',
    "Box(1) = {0,0,0," + [length, width, thickness].map((x) => x / 1000) + "};",
  ];
  holes.forEach(([x, y], i) =>
    lines.push(
      "Cylinder(" +
        (i + 2) +
        ") = {" +
        [
          x / 1000,
          y / 1000,
          -0.001,
          0,
          0,
          (thickness + 2) / 1000,
          diameter / 2000,
        ] +
        "};",
    ),
  );
  lines.push(
    "plate() = BooleanDifference{ Volume{1}; Delete; }{ Volume{2:5}; Delete; };",
    'Physical Volume("plate",1) = {plate()};',
    "base() = Surface In BoundingBox{-1,-1,-1e-5,1,1,1e-5};",
    "top() = Surface In BoundingBox{-1,-1," +
      (thickness / 1000 - 1e-5) +
      ",1,1," +
      (thickness / 1000 + 1e-5) +
      "};",
    'Physical Surface("base",2) = {base()};',
    'Physical Surface("top",3) = {top()};',
    "Mesh.MeshSizeMax = " + mesh / 1000 + ";",
    "Mesh.MinimumCirclePoints = 20;",
    "",
  );
  return { holes, volume, geo: lines.join("\n") };
}
export const dimensions = [
  ["length", "Length", 160, 40, 500],
  ["width", "Width", 100, 40, 500],
  ["thickness", "Thickness", 10, 2, 40],
  ["diameter", "Bore Ø", 8, 2, 30],
  ["edge", "Offset", 14, 2, 80],
  ["mesh", "Mesh max", 5, 1, 20],
];
export function platePanel() {
  const form = document.getElementById("plateA");
  const inputs = {};
  for (const [key, label, value, min, max] of dimensions) {
    const l = document.createElement("label");
    l.textContent = label + " · mm";
    const input = document.createElement("input");
    Object.assign(input, {
      type: "number",
      required: true,
      min,
      max,
      value,
      id: "plate-" + key,
    });
    l.append(input);
    form.append(l);
    inputs[key] = input;
  }
  const values = () =>
    Object.fromEntries(dimensions.map(([k]) => [k, +inputs[k].value]));
  function refresh() {
    const display = document.getElementById("plateView"),
      note = document.getElementById("plateNote");
    const dims = values(),
      { length: l, width: w, diameter: d } = dims;
    try {
      const { holes, volume } = plate(dims);
      display.setAttribute("viewBox", [-4, -4, l + 8, w + 8].join(" "));
      display.innerHTML =
        `<rect width="${l}" height="${w}" fill="#163758" stroke="#63c4ff" stroke-width=".8"/>` +
        holes
          .map(
            ([x, y]) =>
              `<circle cx="${x}" cy="${y}" r="${d / 2}" fill="#06101d" stroke="#82dbff" stroke-width=".75"/>`,
          )
          .join("");
      note.textContent =
        (volume / 1000).toFixed(3) + " cm³ · Offset measured to hole centres";
      document.getElementById("geoA").disabled = false;
    } catch (err) {
      note.textContent = err.message;
      display.replaceChildren();
      document.getElementById("geoA").disabled = true;
    }
  }
  form.oninput = refresh;
  refresh();
  return {
    values,
    set(d) {
      for (const [k] of dimensions) inputs[k].value = d[k];
      refresh();
    },
  };
}
