const get = (id) => document.getElementById(id);
const claims = [
  [
    "Domain rejection",
    "Reject zero or reversed ranges, invalid geometry and partial reference pixels before generating a plan.",
  ],
  [
    "Sampling",
    "Every accepted design must satisfy the first inequality, including equality.",
  ],
  [
    "Coverage",
    "Every accepted design must satisfy the second inequality, including equality.",
  ],
  [
    "Completeness",
    "Every admissible design satisfying both checks must produce a plan. Rejecting everything would fail this obligation.",
  ],
  [
    "Protocol fidelity",
    "Preserve every argument in Source → Slits → Detector → Acquire, including interval endpoints and event count.",
  ],
  [
    "Arithmetic safety",
    "For all u32 inputs, check bounds before widening products and guard division and remainder. No panic or overflow.",
  ],
];
export function initPanels() {
  const buttons = document.querySelectorAll(".views button");
  for (const button of buttons)
    button.onclick = () => {
      for (const b of buttons) {
        get(b.getAttribute("aria-controls")).hidden = b !== button;
        b.setAttribute("aria-pressed", String(b === button));
      }
    };
  claims.forEach(([name, text], i) => {
    const detail = document.createElement("details");
    detail.innerHTML =
      "<summary><span>Pending</span>V" +
      (i + 1) +
      " · " +
      name +
      "</summary><p>" +
      text +
      "</p>";
    get("claims").append(detail);
  });
}
export function refresh(design, probs, spacing, mode) {
  const {
    wave_nm: [w, w1],
    distance_mm: [l, l1],
    separation_um: [d, d1],
    pitch_um: [, p1],
    width_um: [b],
  } = design;
  get("phenomenon").textContent = [
    "Two coherent slits",
    "One open slit",
    "Two incoherent slits",
  ][mode];
  get("law").textContent = "I(y) ∝ sinc²(au)" + (mode ? "" : " cos²(du)");
  get("explain").textContent = [
    "The two amplitudes add. Changing the slit separation moves the fringes within the diffraction envelope.",
    "Only the diffraction envelope remains. Slit width sets its scale. The spacing below is for the two-slit comparison.",
    "Independent phases wash out the fringes. At fixed detected count the normalized shape matches one open slit. Spacing below assumes coherence.",
  ][mode];
  get("substitution").textContent =
    "F = λL/d = " +
    w +
    " × " +
    l +
    " / " +
    d +
    " µm ≈ " +
    spacing.toFixed(3) +
    " mm";
  const canvas = get("curve");
  canvas.width = 1400;
  canvas.height = 236;
  const ctx = canvas.getContext("2d");
  ctx.strokeStyle = "#233745";
  for (let x = 0; x <= 1400; x += 140) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, 236);
    ctx.stroke();
  }
  // Both series come from Rust's finite-pixel detector.
  const curve = (values, color, dash) => {
    const max = Math.max(...values);
    ctx.strokeStyle = color;
    ctx.setLineDash(dash);
    ctx.lineWidth = 3;
    ctx.beginPath();
    values.forEach((v, i) =>
      ctx.lineTo((1400 * (i + 0.5)) / values.length, 224 - (208 * v) / max),
    );
    ctx.stroke();
  };
  curve(probs.control, "#92aabf", [9, 8]);
  curve(probs.current, "#69e6c3", []);
  function check(id, label, left, right) {
    const el = get(id);
    el.dataset.fail = String(left > right);
    el.textContent =
      (left <= right ? "PASS" : "FAIL") +
      " · " +
      label +
      "   " +
      left.toLocaleString("en-US") +
      (left <= right ? " ≤ " : " > ") +
      right.toLocaleString("en-US");
  }
  check("ineq1", "4 pMax dMax ≤ λMin LMin", 4 * p1 * d1, w * l);
  check("ineq2", "5 λMax LMax ≤ WMin dMin", 5 * w1 * l1, b * d);
}
