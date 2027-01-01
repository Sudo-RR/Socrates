const chromium = require("@sparticuz/chromium"),
  pw = require("playwright-core"),
  assert = require("node:assert");
(async () => {
  const b = await pw.chromium.launch({
    args: chromium.args,
    executablePath: await chromium.executablePath(),
    headless: true,
  });
  try {
    let p = await b.newPage({ viewport: { width: 1360, height: 920 } }),
      errors = [];
    p.on("pageerror", (e) => {
      console.error(e);
      errors.push(e);
    });
    p.on("console", (e) => {
      if (e.type() === "error") console.error(e.text());
    });
    await p.goto("file://" + process.cwd() + "/young-lab.html");
    await p.waitForTimeout(500);
    await p.evaluate(() => document.fonts.ready);
    assert(
      await p.evaluate(() =>
        ["Plex", "PlexMono"].every((name) =>
          Array.from(document.fonts).some(
            (face) => face.family === name && face.status === "loaded",
          ),
        ),
      ),
    );
    assert.equal(await p.innerText("#displayMode"), "Prediction");
    const lemmas = await p.locator("#lemmas button").allTextContents();
    assert.equal(lemmas.length, 22);
    for (const name of ["accepted","rejected","productsFit","compiled_period","mechanical","admitted","compiled","optical","rail_equiv","exposure_equiv","guarded_exposure"]) assert(lemmas.includes(name));
    await p.click("#exploreProfiles");
    const landscape = p.frameLocator("#profilesDialog iframe");
    await landscape.locator("input").uncheck();
    await landscape.locator("select").selectOption("inadmissible");
    assert.match(await landscape.locator("main").innerText(), /Prediction withheld/);
    await landscape.getByText("Campaign replay").click();
    await landscape.locator("select").selectOption({index: 2});
    assert.match(await landscape.locator("main").innerText(), /1000 \/ 3000/);
    await landscape.getByText("Discovery", {exact: true}).click();
    await landscape.getByLabel("Synthetic source").selectOption({index: 2});
    assert.match(await landscape.locator("#outcome").innerText(), /All rejected/);
    await landscape.getByText("Benchmark", {exact: true}).click();
    assert.match(await landscape.locator("main").innerText(), /Rust/);
    await landscape.getByText("Handover", {exact: true}).click();
    assert.match(await landscape.locator("#digest").innerText(), /^[a-f0-9]{64}$/);
    const packet = p.waitForEvent("download");
    await landscape.locator("#packet").click();
    assert.equal((await packet).suggestedFilename(), "young-review.json");
    await p.click("#profilesDialog button");
    await p.click("#inspectProof");
    assert.match(await p.innerText("#content"), /theorem fringe_period/);
    await p.keyboard.press("Escape");
    const [usd] = await Promise.all([
      p.waitForEvent("download"),
      p.click("#usd"),
    ]);
    await usd.saveAs("/tmp/bench.usda");
    assert.match(
      require("node:fs").readFileSync("/tmp/bench.usda", "utf8"),
      /def Mesh "Part_0"/,
    );
    assert(await p.isHidden("#campaign"));
    await p.click("#reviewTab");
    for (const [i, label] of [
      "1.33 pixels",
      "full-well",
      "Accepted",
      "Review",
    ].entries()) {
      await p.locator("#attempts button").nth(i).click();
      assert((await p.innerText("#decision")).includes(label));
    }
    await p.click("#benchTab");
    console.log(await p.locator(".hud").innerText());
    await p.selectOption("#mode", { index: 1 });
    await p.selectOption("#mode", { index: 2 });
    await p.selectOption("#mode", { index: 0 });
    await p.selectOption("#rate", "10000");
    await p.click("#run");
    await p.waitForFunction(
      () => document.querySelector("progress").value === 10000,
      null,
      { timeout: 20000 },
    );
    assert.equal(await p.innerText("#displayMode"), "Acquired");
    const [download] = await Promise.all([
      p.waitForEvent("download"),
      p.click("#save"),
    ]);
    await p.setInputFiles("#archive", await download.path());
    await p.waitForSelector("#replay", { timeout: 5000 });
    assert.match(await p.innerText("#content"), /10000 hits/);
    await p.keyboard.press("Escape");
    const run = JSON.parse(
      require("node:fs").readFileSync(await download.path()),
    );
    assert.equal(
      run.counts.reduce((a, b) => a + b),
      10000,
    );
    await p.screenshot({ path: "/tmp/view.png", fullPage: true });
    await p.click('[aria-controls="theory"]');
    assert.match(await p.innerText("#substitution"), /2.120/);
    await p.screenshot({ path: "/tmp/theory.png", fullPage: true });
    await p.click('[aria-controls="proof"]');
    assert.equal(await p.locator("#claims details").count(), 6);
    await p.selectOption("#preset", { label: "At tolerance" });
    assert.match(await p.innerText("#ineq1"), /FAIL/);
    await p.selectOption("#preset", { label: "Too far" });
    assert.match(await p.innerText("#ineq2"), /FAIL/);
    await p.click('[aria-controls="stage"]');
    await p.click("#top");
    await p.click("#home");
    for (let label of ["Too close", "At tolerance", "Too far", "Ready"]) {
      await p.selectOption("#preset", { label });
      assert.equal(await p.isDisabled("#run"), label !== "Ready");
    }
    await p.click("#campaignTab");
    await p.click("#launch");
    await p.click("#fault");
    await p.waitForSelector("#manual");
    assert.match(await p.innerText("#state"), /Offline/);
    await p.click("#launch");
    await p.waitForSelector("#manual");
    assert.equal(await p.locator("#results div").count(), 3);
    await p.screenshot({ path: "/tmp/campaign.png", fullPage: true });
    await p.locator("summary").filter({ hasText: "Review paired" }).click();
    await p.click("#example");
    assert.match(await p.innerText("#verdict"), /spacing-discrepancy/);
    await p.setInputFiles("#observations", {
      name: "incomplete.json",
      mimeType: "application/json",
      buffer: Buffer.from("{}"),
    });
    await p.waitForFunction(() =>
      document
        .querySelector("#verdict")
        .textContent.includes("Missing provenance"),
    );
    await p.setInputFiles("#observations", "synthetic-pairs.json");
    await p.waitForFunction(() =>
      document
        .querySelector("#verdict")
        .textContent.includes("weak-control-separation"),
    );
    await p.selectOption("#strategy", "recover");
    await p.click("#launch");
    await p.click("#fault");
    await p.waitForSelector("#manual");
    assert.match(await p.innerText("#state"), /fixed station/);
    await p.selectOption("#strategy", "agent");
    await p.click("#launch");
    await p.waitForSelector("#manual");
    assert.match(await p.innerText("#results"), /Target missed/);
    await p.screenshot({ path: "/tmp/agent.png", fullPage: true });
    await p.click("#manual");
    assert.equal(await p.isDisabled("#run"), false);
    await p.setViewportSize({ width: 390, height: 850 });
    await p.waitForTimeout(300);
    assert(await p.evaluate(() => document.body.scrollWidth <= innerWidth));
    for (const id of ["theory", "proof"]) {
      await p.click('[aria-controls="' + id + '"]');
      assert(await p.evaluate(() => document.body.scrollWidth <= innerWidth));
    }
    for (const width of [320, 390, 820]) {
      await p.setViewportSize({ width, height: 850 });
      for (const id of ["reviewTab", "campaignTab", "benchTab"]) {
        await p.click("#" + id);
        assert(
          await p.evaluate(() => document.body.scrollWidth <= innerWidth),
          id + " at " + width,
        );
      }
    }
    assert.equal(errors.length, 0);
    assert.equal(await p.locator("#stage canvas").count(), 1);
  } finally {
    await b.close();
  }
})();
