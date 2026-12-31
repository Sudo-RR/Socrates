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
    await p.click("#assemblyTab");
    await p.waitForTimeout(750);
    await p.screenshot({ path: "/tmp/assembly.png", fullPage: true });
    assert(await p.isEnabled("#transferA"));
    assert.equal(await p.locator("#viewportA canvas").count(), 1);
    const download = async (selector) => {
      const [file] = await Promise.all([
        p.waitForEvent("download"),
        p.click(selector),
      ]);
      return fs.readFileSync(await file.path());
    };
    const bytes = await download("#glbA");
    assert.equal(bytes.toString("ascii", 0, 4), "glTF");
    assert.equal(bytes.readUInt32LE(8), bytes.length);
    const data = JSON.parse(
      bytes.toString("utf8", 20, 20 + bytes.readUInt32LE(12)),
    );
    assert(data.nodes.some((e) => e.name === "sensor_3"));
    await p.fill("#posX", "1240");
    await p.click("#editA button:first-of-type");
    await p.click("#transferA");
    assert.equal(await p.inputValue("#railL"), "990");
    await p.click("#assemblyTab");
    await p.click('[aria-label="sensor_3 input"]');
    assert(await p.isDisabled("#transferA"));
    await p.click('[aria-label="slits_2 output"]');
    await p.click('[aria-label="sensor_3 input"]');
    assert(await p.isEnabled("#transferA"));
    await p.click('[data-add="scope"]');
    await p.click('[aria-label="laser_1 output"]');
    await p.click('[aria-label="scope_4 input"]');
    assert.match(await p.innerText("#msgA"), /Incompatible/);
    await p.click("#undoA");
    await p.fill("#plate-edge", "4");
    assert(await p.isDisabled("#geoA"));
    await p.fill("#plate-edge", "14");
    assert.match((await download("#geoA")).toString(), /Physical Volume/);
    const json = await download("#saveA");
    assert.equal(JSON.parse(json).project.entities.length, 3);
    await p.selectOption("#presetA", { index: 1 });
    await p.click("#newA");
    await p.screenshot({ path: "/tmp/rc.png", fullPage: true });
    assert.match(
      (await download("#rcA button")).toString(),
      /R1 vin vout 1000/,
    );
    await p.setInputFiles("#fileA", {
      name: "assembly.json",
      mimeType: "application/json",
      buffer: json,
    });
    await p.waitForFunction(
      () => !document.querySelector("#transferA").disabled,
    );
    for (const width of [320, 390, 820, 1080, 1280, 1920]) {
      await p.setViewportSize({ width, height: 860 });
      assert(
        await p.evaluate(() => document.body.scrollWidth <= innerWidth),
        "overflow " + width,
      );
    }
    assert.equal(errors.length, 0);
    console.log("Assembly browser checks passed");
  } finally {
    await b.close();
  }
})();
