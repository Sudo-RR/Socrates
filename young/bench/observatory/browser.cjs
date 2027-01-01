const { chromium } = require("playwright-core"),
  ch = require("@sparticuz/chromium"),
  assert = require("node:assert/strict");
(async () => {
  const b = await chromium.launch({
    args: ch.args,
    executablePath: await ch.executablePath(),
  });
  try {
    const p = await b.newPage({ viewport: { width: 1440, height: 1000 } }),
      errors = [];
    p.on("pageerror", (e) => {
      errors.push(e.message);
      console.error(e);
    });
    p.on("request", (r) => {
      if (/^https?:/.test(r.url())) errors.push(r.url());
    });
    p.setDefaultTimeout(6500);
    await p.goto("file://" + process.cwd() + "/socrates.html");
    await p.locator("#stage canvas").waitFor();
    const data = await p.evaluate(() => window.CAMPAIGN);
    for (const c of data.candidates) {
      await p.locator('[data-case="' + c.id + '"]').click();
      assert.equal(await p.locator("#empty-graph").isVisible(), !c.prediction);
    }
    await p.click("[data-open=search]");
    assert.equal(await p.locator("[data-grid]:disabled").count(), 3);
    await p.selectOption("#rival", "3");
    await p.locator('[data-grid="0"]').click();
    assert.equal(await p.innerText("#m-rail"), "750 mm");
    assert.equal(await p.innerText("#m-slit"), "180 μm");
    await p.click("[data-open=rehearse]");
    await p.click("#freezeStudy");
    assert.match(await p.innerText("#assessment"), /Inconclusive/);
    await p.selectOption("#outcome", "flat");
    assert.match(await p.innerText("#assessment"), /All tested/);
    await p.selectOption("#outcome", "0");
    assert.match(await p.innerText("#assessment"), /Only model 0/);
    await p.keyboard.press("Escape");
    await p.click('[data-case="4"]');
    assert.equal(await p.locator("#reflegend").isVisible(), false);
    await p.click("[data-open=rehearse]");
    assert.match(await p.innerText("#frozenSummary"), /750 mm/);
    await p.keyboard.press("Escape");
    await p.click("[data-open=evidence]");
    assert.match(await p.innerHTML("#dialog-content"), /robust_design/);
    await p.keyboard.press("Escape");
    await p.click("[data-open=platform]");
    assert.equal(await p.locator('a[href^="physical-lab"]').count(), 12);
    await p.keyboard.press("Escape");
    await p.setViewportSize({ width: 390, height: 844 });
    assert(
      await p.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    if (data.verification.includes("Rust")) {
      await p.click('[data-case="0"]');
      await p.click('[data-open="operations"]');
      assert.equal(JSON.parse(await p.innerText("#trace")).status, "completed");
      for (const fault of ["busy:0", "interlock:0", "budget"]) {
        await p.selectOption("#fault", fault);
        const trace = JSON.parse(await p.innerText("#trace"));
        assert.equal(trace.spent, 0);
        assert.notEqual(trace.status, "completed");
      }
    }
    assert.deepEqual(errors, []);
  } finally {
    await b.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
