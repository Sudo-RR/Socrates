import { Vector3 } from "three";
function exportStage(scene, design) {
  scene.updateMatrixWorld(true);
  let data =
    '#usda 1.0\n(\n defaultPrim = "Bench"\n upAxis = "Y"\n metersPerUnit = 1\n)\ndef Xform "Bench" {\n custom string description = "Schematic simulation. Display dimensions exaggerated."\n';
  for (const [key, val] of Object.entries(design))
    data +=
      " custom double " +
      key +
      " = " +
      (Array.isArray(val) ? val[0] : val) +
      "\n";
  let index = 0;
  scene.traverseVisible((obj) => {
    if (!obj.isMesh || !obj.geometry.attributes.position) return;
    const geo = obj.geometry,
      points = geo.attributes.position,
      xyz = [],
      v = new Vector3();
    for (let i = 0; i < points.count; i++) {
      v.fromBufferAttribute(points, i).applyMatrix4(obj.matrixWorld);
      xyz.push(
        "(" +
          v
            .toArray()
            .map((n) => n.toFixed(6))
            .join(",") +
          ")",
      );
    }
    const ids = geo.index ? Array.from(geo.index.array) : xyz.map((_, i) => i);
    const rgb = obj.material.color?.toArray() || [1, 1, 1];
    data +=
      ' def Mesh "Part_' +
      index++ +
      '" {\n point3f[] points = [' +
      xyz +
      "]\n int[] faceVertexCounts = [" +
      Array(ids.length / 3).fill(3) +
      "]\n int[] faceVertexIndices = [" +
      ids +
      "]\n color3f[] primvars:displayColor = [(" +
      rgb +
      ')]\n uniform token subdivisionScheme = "none"\n }\n';
  });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([data + "}\n"], { type: "text/plain" }),
  );
  a.download = "bench.usda";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
function graph(canvas, values, tint, center = false) {
  canvas.width = 540;
  canvas.height = 156;
  const c = canvas.getContext("2d");
  c.strokeStyle = "#193653";
  for (let i = 0; i <= 540; i += 54) c.strokeRect(i, 0, 54, 156);
  for (let i = 0; i < 156; i += 39) c.strokeRect(0, i, 540, 39);
  const max = Math.max(0.0000001, ...values.map(Math.abs));
  if (center) {
    c.strokeStyle = "#42617d";
    c.strokeRect(0, 78, 540, 0);
  }
  c.beginPath();
  values.forEach((n, i) =>
    c.lineTo(
      (540 * i) / (values.length - 1),
      (center ? 78 : 148) - (n * (center ? 70 : 134)) / max,
    ),
  );
  c.strokeStyle = tint;
  c.lineWidth = 3.5;
  c.stroke();
  if (!center) {
    c.lineTo(540, 148);
    c.lineTo(0, 148);
    c.closePath();
    const wash = c.createLinearGradient(0, 0, 0, 148);
    wash.addColorStop(0, tint + "3a");
    wash.addColorStop(1, tint + "04");
    c.fillStyle = wash;
    c.fill();
  }
}
export function station({ scene, $ }) {
  let current,
    last,
    complete = false;
  function note(text) {
    const row = document.createElement("div");
    row.textContent = new Date().toTimeString().slice(0, 8) + "    " + text;
    $("events").prepend(row);
    if ($("events").children.length > 40) $("events").lastChild.remove();
  }
  const files = JSON.parse($("sources").textContent);
  let selected;
  function choose(b) {
    selected = b;
    for (const button of $("lemmas").children)
      button.setAttribute("aria-pressed", String(b === button));
    $("snippet").textContent = b.source;
  }
  for (const [name, s] of Object.entries(files)) {
    for (const match of s.matchAll(/^theorem (\w+)[\s\S]*?(?=\n\n|$)/gm)) {
      const b = document.createElement("button");
      b.textContent = match[1];
      b.file = name;
      b.source = s.slice(match.index).split(/\n\n/)[0];
      b.onclick = () => choose(b);
      $("lemmas").append(b);
      if (b.textContent === "fringe_period") choose(b);
    }
  }
  function dialog(title, body) {
    $("docTitle").textContent = title;
    $("content").textContent = body;
    $("replay").hidden = true;
    $("reader").showModal();
  }
  $("inspectProof").onclick = () => dialog(selected.file, selected.source);
  $("obligations").onclick = () => {
    document.querySelector("[aria-controls=proof]").click();
    $("proof").scrollIntoView({ block: "nearest" });
  };
  $("usd").disabled = !scene;
  $("usd").onclick = () => exportStage(scene, current);
  $("loadRun").onclick = () => $("archive").click();
  $("archive").onchange = async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    try {
      if (f.size > 3000000) throw Error();
      const { counts, detected, design, mode } = JSON.parse(await f.text());
      if (
        mode !== "unverified-rust-simulation" ||
        !Array.isArray(counts) ||
        counts.length < 2 ||
        counts.length > 1200 ||
        !counts.every((n) => Number.isSafeInteger(n) && n >= 0 && n <= 50000) ||
        counts.reduce((a, b) => a + b) !== detected ||
        detected > 50000 ||
        !design
      )
        throw Error();
      dialog(
        "Imported detector counts",
        f.name +
          " · " +
          detected +
          " hits · unverified file\n" +
          JSON.stringify(design, null, 2),
      );
      $("replay").hidden = false;
      graph($("replay"), counts, "#5ae8ff");
      $("loadStatus").textContent = "Inspected " + f.name;
      note("Imported counts for review");
    } catch {
      $("loadStatus").textContent =
        "Choose a valid exported manual run (up to 3 MB).";
    } finally {
      e.target.value = "";
    }
  };
  function update({
    total,
    design,
    bins,
    expected,
    baseline,
    blocked,
    active,
    color,
  }) {
    current = design;
    const w = design.wave_nm[0],
      l = design.distance_mm[0],
      d = design.separation_um[0];
    if (last !== design) {
      last = design;
      complete = false;
      note(
        w + " nm · " + (blocked ? "Geometry rejected" : "Geometry accepted"),
      );
      graph(
        $("trend"),
        Array.from({ length: 101 }, (_, i) => ((400 + i * 3) * l) / d),
        "#60dfff",
      );
      $("trendHi").textContent = ((700 * l) / d / 1000).toPrecision(3);
      $("trend").parentElement.nextElementSibling.textContent =
        ((400 * l) / d / 1000).toFixed(2) +
        " → " +
        ((700 * l) / d / 1000).toFixed(2) +
        " mm · 400–700 nm";
      graph($("profile"), baseline, "#60a7ff");
    }
    if (total === design.events && !complete) {
      note("Target reached · " + total + " counts");
      complete = true;
    }
    const diff = bins.map((x, i) => x - total * expected[i]);
    graph($("resid"), diff, "#55ebff", true);
    const scale = Math.max(...diff.map(Math.abs));
    $("residHi").textContent = scale ? "+" + scale.toFixed(1) : "–";
    $("residLo").textContent = scale ? "−" + scale.toFixed(1) : "–";
    $("err").textContent = total
      ? "RMS " +
        Math.sqrt(diff.reduce((a, x) => a + x * x, 0) / bins.length).toFixed(2)
      : "";
    $("errcaption").textContent = total
      ? "Counts − model · ±15 mm"
      : "Awaiting acquisition";
    $("stream").textContent =
      total.toLocaleString() +
      " / " +
      design.events.toLocaleString() +
      " hits · " +
      bins.length +
      " pixels";
    const v = total ? bins : expected,
      peak = Math.max(...v, 1e-10),
      canvas = $("slice");
    canvas.width = v.length;
    canvas.height = 80;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = color;
    v.forEach((x, i) => {
      ctx.globalAlpha = Math.sqrt(x / peak);
      ctx.fillRect(i, 0, 1, 80);
    });
    $("origin").textContent =
      (total ? "Simulated counts" : "Predicted intensity") + " · " + w + " nm";
  }
  return { note, update };
}
