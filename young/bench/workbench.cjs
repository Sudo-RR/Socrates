const { chromium } = require("playwright-core"),
  ch = require("@sparticuz/chromium"),
  assert = require("node:assert/strict");
(async () => {
  const b = await chromium.launch({
    args: ch.args.filter((x) => x !== "--disable-web-security"),
    executablePath: await ch.executablePath(),
    headless: true,
  });
  try {
    const p = await b.newPage({ viewport: { width: 1420, height: 950 } });
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    p.on("response", async (r) => {
      if (!r.ok()) console.error(r.status(), await r.text());
    });
    await p.goto("http://127.0.0.1:8731");
    const click = (name) =>
      p.getByRole("button", { name, exact: true }).click();
    await click("Run simulation");
    await p.waitForSelector("#results polyline");
    await p.selectOption("#example", "rc");
    await p.getByTitle(/^supply /).waitFor();
    await click("Sweep");
    await p.selectOption("#axis", { label: "source · V" });
    await p.selectOption("#probe", "filter");
    await p.fill("#goal", "3.16");
    await click("Evaluate settings");
    await p.getByText(/Closest setting 5 · within tolerance/).waitFor();
    await p.selectOption("#method", "bisect");
    await p.fill("#gridValues", "4,6");
    await click("Evaluate settings");
    await p.getByText(/target reached/).waitFor();
    await p.selectOption("#method", "pairs");
    await p.selectOption("#axisB", { label: "filter · ohm" });
    await p.fill("#valuesB", "900,1000");
    await p.selectOption("#claim", "increasing");
    await p.fill("#gridValues", "4,6");
    await p.fill("#goal", "4.025");
    await click("Evaluate settings");
    await p.getByText(/Closest setting 6 \/ 900/).waitFor();
    await p.getByText(/Sampled trend · supported · 2 intervals/).waitFor();
    await click("Apply closest");
    const applied = p.waitForRequest((r) => r.url().endsWith("/run"));
    await click("Run simulation");
    const updated = (await applied).postDataJSON().nodes;
    assert.equal(updated.source.parameters.V, 6);
    assert.equal(updated.filter.parameters.ohm, 900);
    await click("Projects");
    await p.fill("#projectName", "RC baseline");
    await click("Store copy");
    await click("RC baseline");
    await click("New");
    await click("+ supply · V");
    await click("+ rc · V");
    await p.locator("#inspector select").selectOption("supply1");
    await click("Run simulation");
    await p.waitForSelector("#results polyline");
    await click("Experiment");
    await click("Run experiment");
    await p.getByText(/n2 · ngspice · 4.90/).waitFor();
    await click("Close");
    await click("Circuit lab");
    await click("Acquire waveform");
    await p.waitForSelector("#wave polyline");
    assert.ok(
      Math.abs(
        Number((await p.locator("#wave").innerText()).split(" ")[1]) -
          (1 - Math.exp(-1)),
      ) < 0.002,
    );
    await click("Close");
    await click("Solver studies");
    await p.selectOption("#case", "ngspice");
    await click("Run study");
    await p.waitForSelector("#report polyline");
    await click("Close");
    await click("Solid mechanics & heat");
    for (const label of ["Mesh", "Elmer · heat", "CalculiX · tension"]) {
      await click(label);
      await p.waitForSelector("canvas");
      await p.getByText("field.vtu", { exact: true }).waitFor();
      await p.getByText("part.usda", { exact: true }).waitFor();
    }
    await click("New");
    await click("+ extrusion");
    await p.locator("#graph canvas").waitFor();
    await click("Mesh");
    await p.locator("#results canvas").waitFor();
    await click("Duplicate body");
    await click("Mesh");
    await p.locator("#results canvas").waitFor();
    await click("Detach body 2");
    assert.deepEqual(errors, []);
  } finally {
    await b.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
