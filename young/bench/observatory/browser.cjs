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
    for (const id of [0, 1, 3, 2]) {
      const row = p.locator("#model-" + id);
      await row.focus();
      await p.keyboard.press("Enter");
      assert.equal(await row.getAttribute("aria-pressed"), "true");
      assert.equal(
        await p.innerText("#m-vis"),
        data.candidates[id].profile.visibility_pct + "%",
      );
      assert.equal(await p.evaluate(() => scrollY), 0);
      const points = await row.locator("polyline").getAttribute("points");
      const expected = data.candidates[id].prediction
        .map((v, i) => i + "," + (100 - 98 * v))
        .join(" ");
      assert.equal(points, expected);
    }
    assert.equal(await p.locator("#scores i").count(), 12);
    assert.equal(await p.locator("#scores .denied").count(), 3);
    await p.click("[data-open=studio]");
    await p.locator("#dialog-content img").evaluate((img) => img.decode());
    await p.keyboard.press("Escape");
    await p.click("#zoomPlot");
    assert(await p.isVisible("#largePlot"));
    await p.keyboard.press("Escape");
    const latencies = await p.evaluate(() =>
      [...document.querySelectorAll("[data-case]")].map((node) => {
        const start = performance.now();
        node.click();
        return performance.now() - start;
      }),
    );
    console.log("Max synchronous selection ms", Math.max(...latencies));
    for (const c of data.candidates) {
      await p.locator('[data-case="' + c.id + '"]').click();
      assert.equal(await p.locator("#empty-graph").isVisible(), !c.prediction);
      if (!c.prediction) {
        assert(!(await p.innerText("#difference")).includes("RMS gap"));
        assert(
          (await p.textContent("#decision")).includes(c.decision.reasons[0]),
        );
      }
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
    await p.click("[data-open=discovery]");
    await p.selectOption("#chapter", {index: 6});
    assert.equal(await p.inputValue("#step"), "6");
    assert(await p.isVisible("#reading svg"));
    const slide = async (id, value) =>
      p.locator(id).evaluate((node, v) => {
        node.value = v;
        node.dispatchEvent(new Event("input"));
      }, value);
    for (const backend of ["analytical", "shot-read"]) {
      await p.selectOption("#backend", backend);
      const run = data.discovery.events.find((e) => e.id === backend).data
        .results;
      await slide("#step", 0);
      for (const [index, row] of run.landscape.evaluations.entries()) {
        await slide("#item", index);
        assert((await p.innerText("#reading")).includes(row.status));
        if (row.reason)
          assert(!(await p.innerText("#reading")).includes("bits per"));
      }
      for (let step = 1; step <= 6; step++) {
        await slide("#step", step);
        if (step <= 2) {
          assert.equal(await p.locator("#reading circle").count(), 8);
          const plan = JSON.parse(await p.textContent("#provenance")).plan;
          assert.deepEqual(plan, run.comparisons[step - 1].plan);
        }
        if (step === 3) {
          assert.match(await p.innerText("#reading"), /undersampled/);
          assert.equal(await p.locator("#reading svg").count(), 0);
        }
        if (step === 6) {
          await p.focus("#item");
          await p.keyboard.press("End");
          assert.match(await p.innerText("#reading"), /3 remaining/);
        }
      }
    }
    await p.keyboard.press("Escape");
    await p.click("[data-open=rehearse]");
    assert.match(await p.innerText("#frozenSummary"), /750 mm/);
    await p.keyboard.press("Escape");
    await p.emulateMedia({ reducedMotion: "reduce" });
    await p.setViewportSize({ width: 390, height: 844 });
    assert(
      await p.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    await p.click("[data-open=discovery]");
    await slide("#step", 4);
    assert(
      await p
        .locator(".dialog")
        .evaluate((e) => e.scrollWidth <= e.clientWidth + 1),
    );
    await p.keyboard.press("Escape");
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
