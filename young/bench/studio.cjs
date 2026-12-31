const { chromium } = require("playwright-core"),
  ch = require("@sparticuz/chromium"),
  assert = require("node:assert/strict"),
  fs = require("node:fs");
(async () => {
  const browser = await chromium.launch({
    args: ch.args,
    executablePath: await ch.executablePath(),
    headless: true,
  });
  try {
    const p = await browser.newPage({
        viewport: { width: 1440, height: 1050 },
      }),
      errors = [];
    p.on("pageerror", (e) => {
      console.error(e);
      errors.push(e);
    });
    await p.goto("file://" + process.cwd() + "/young-lab.html");
    await p.click("#studioTab");
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: "/tmp/studio.png", fullPage: true });
    assert.equal(await p.locator("#matrix button").count(), 24);
    assert.equal(await p.isDisabled("#sendSweep"), false);
    await p.click("#wire0");
    assert(await p.isDisabled("#sendSweep"));
    assert(await p.isDisabled("#reviewFile"));
    await p.click("#backEdit");
    assert(await p.isEnabled("#sendSweep"));
    await p.click("#forwardEdit");
    await p.click("#wire0");
    await p.selectOption("#railL", "200");
    assert(await p.isDisabled("#sendSweep"));
    await p.click("#chooseFirst");
    const save = async (id) => {
      const [file] = await Promise.all([
        p.waitForEvent("download"),
        p.click(id),
      ]);
      return JSON.parse(fs.readFileSync(await file.path()));
    };
    const study = await save("#saveStudy");
    await p.fill("#sweepWaves", "450,450");
    await p.click("#purpose button");
    assert(await p.isDisabled("#saveStudy"));
    await p.fill("#sweepWaves", "455, 625");
    await p.click("#purpose button");
    assert.equal(await p.locator("#waveRows tr").count(), 2);
    const load = (data) =>
      p.setInputFiles("#studyFile", {
        name: "study.json",
        mimeType: "application/json",
        buffer: Buffer.from(JSON.stringify(data)),
      });
    await load({ ...study, verified: true });
    await p.waitForFunction(() =>
      document.querySelector("#studyNotice").textContent.includes("Unexpected"),
    );
    assert.equal(await p.locator("#waveRows tr").count(), 2);
    await load(study);
    await p.waitForFunction(() =>
      document.querySelector("#studyNotice").textContent.includes("loaded"),
    );
    const packet = await save("#reviewFile");
    assert.deepEqual(packet.study, study);
    assert(packet.obligations.every((x) => x.status === "pending"));
    await p.click("#settings summary");
    await p.fill("#agentSetup", '{"authorized":true}');
    await p.click("#applyAgent");
    assert.deepEqual(await save("#saveStudy"), study);
    await p.fill(
      "#agentSetup",
      JSON.stringify({ ...study.setup, distance_mm: 990, pitch_um: 50 }),
    );
    await p.click("#applyAgent");
    assert.equal(await p.inputValue("#railL"), "990");
    await p.click("#claimList button");
    await p.keyboard.press("Escape");
    for (const width of [320, 390, 820, 1024, 1280, 1920]) {
      await p.setViewportSize({ width, height: 900 });
      assert(
        await p.evaluate(() => document.body.scrollWidth <= innerWidth),
        "overflow " + width,
      );
    }
    await p.click("#sendSweep");
    assert(await p.isDisabled("#studioTab"));
    await p.waitForSelector("#manual");
    assert.equal(await p.locator("#results div").count(), 3);
    assert.equal(JSON.parse(await p.inputValue("#proposal")).distance_mm, 990);
    await p.click("#studioTab");
    assert.match(await p.innerText("#boundStudy"), /Matches current design/);
    const record = await save("#recordSave");
    const replayFile = (data) =>
      p.setInputFiles("#recordFile", {
        name: "trial.json",
        mimeType: "application/json",
        buffer: Buffer.from(JSON.stringify(data)),
      });
    await replayFile(record);
    await p.waitForFunction(() =>
      document
        .querySelector("#replayState")
        .textContent.includes("File reproduced"),
    );
    fs.writeFileSync("/tmp/young-record.json", JSON.stringify(record));
    record.trace.job.spent++;
    await replayFile(record);
    await p.waitForFunction(() =>
      document
        .querySelector("#replayState")
        .textContent.includes("Replay failed"),
    );
    await p.selectOption("#railL", "200");
    assert.match(await p.innerText("#boundStudy"), /Earlier design/);
    assert.equal(errors.length, 0);
    console.log("Studio passed");
  } finally {
    await browser.close();
  }
})();
