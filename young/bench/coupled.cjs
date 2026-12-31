const { chromium } = require("playwright-core"),
  ch = require("@sparticuz/chromium"),
  fs = require("node:fs"),
  assert = require("node:assert/strict");
(async () => {
  const b = await chromium.launch({
    args: ch.args,
    executablePath: await ch.executablePath(),
    headless: true,
  });
  try {
    const p = await b.newPage({ viewport: { width: 1440, height: 940 } }),
      errors = [];
    p.on("pageerror", (e) => {
      console.error(e);
      errors.push(e);
    });
    p.setDefaultTimeout(12000);
    await p.goto("file://" + process.cwd() + "/young-lab.html");
    await p.click("#coupledTab");
    await p.waitForTimeout(600);
    await p.screenshot({ path: "/tmp/multi.png", fullPage: true });
    assert.equal(await p.locator("#cScene canvas").count(), 1);
    assert.equal(await p.locator("#cProof button").count(), 6);
    const save = async (id) => {
      const [file] = await Promise.all([
        p.waitForEvent("download"),
        p.click(id),
      ]);
      return fs.readFileSync(await file.path(), "utf8");
    };
    const original = JSON.parse(await save("#cSave"));
    await p.click("#cAdd");
    assert.equal(await p.locator("#cStages select").count(), 2);
    await p.selectOption('[aria-label="Stage 1"]', "Ramp");
    await p.click("#cReset");
    fs.writeFileSync(
      "/tmp/interferometer.json",
      JSON.stringify(original, null, 2),
    );
    fs.writeFileSync("/tmp/synthetic-scope.csv", await save("#cCsv"));
    fs.writeFileSync("/tmp/review-request.json", await save("#cRequest"));
    assert.equal(
      JSON.parse(fs.readFileSync("/tmp/review-request.json")).claims.length,
      6,
    );
    const apply = () => p.click("#cForm button:first-of-type");
    await p.fill("[name=bore]", "22");
    await apply();
    assert(await p.isDisabled("#cSave"));
    await p.fill("[name=bore]", "14");
    await p.selectOption("[name=profile]", "Square");
    await apply();
    assert.match(await p.innerText("#cFeatures"), /Extrude/);
    await p.click("#cMesh");
    await p.click("#cFit");
    await p.getByRole("button", { name: "Thermal", exact: true }).click();
    await p.selectOption("[name=material]", "Copper");
    await apply();
    await p.getByRole("button", { name: "Control", exact: true }).click();
    await p.fill("[name=trip]", "1");
    await apply();
    assert.match(await p.innerText("#cPhase"), /Tripped/);
    await p.getByRole("button", { name: "Optics", exact: true }).click();
    await p.selectOption("[name=arm]", "Reference only");
    await apply();
    assert.match(await p.innerText("#cWarnings"), /modulation/);
    await p.click("#cPlay");
    await p.waitForTimeout(200);
    await p.click("#cPlay");
    await p.setInputFiles("#cFile", "/tmp/interferometer.json");
    await p.waitForFunction(
      () => document.querySelector("#cPhase").textContent === "Complete",
    );
    assert.deepEqual(JSON.parse(await save("#cSave")), original);
    for (const width of [320, 390, 820, 1150, 1280, 1920]) {
      await p.setViewportSize({ width, height: 860 });
      await p.waitForTimeout(180);
      assert(
        await p.evaluate(() => document.body.scrollWidth <= innerWidth),
        "overflow " + width,
      );
    }
    assert.deepEqual(errors, []);
    console.log("Coupled study passed");
  } finally {
    await b.close();
  }
})();
