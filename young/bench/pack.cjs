const { chromium } = require("playwright-core"),
  ch = require("@sparticuz/chromium"),
  assert = require("node:assert/strict");
(async () => {
  const b = await chromium.launch({
    args: ch.args,
    executablePath: await ch.executablePath(),
  });
  try {
    const p = await b.newPage({ viewport: { width: 1440, height: 980 } }),
      errors = [];
    p.on("pageerror", (e) => {
      errors.push(e.message);
      console.error(e.message);
    });
    p.setDefaultTimeout(8000);
    await p.goto("file://" + process.cwd() + "/physical-lab.html");
    await p.waitForTimeout(1100);
    if (process.env.SHOTS) await p.screenshot({ path: "/tmp/pack.png" });
    const live = p.frameLocator("#preview");
    await live.locator("#stage canvas").waitFor();
    await live.locator("#top").click();
    await p.locator("#cases button").first().waitFor();
    const profiles = await p.evaluate(
      () =>
        document.querySelector("#results").contentWindow.profileCampaign
          .candidates,
    );
    assert.equal(profiles.length, 25);
    for (const [i, r] of profiles.entries()) {
      await p.locator("#cases button").nth(i).click();
      for (const id of ["premise", "meaning", "experiment"])
        assert((await p.locator("#" + id).textContent()).length > 15);
      assert.equal(
        await live.locator("#distance_mm").inputValue(),
        String(r.setup.rail_mm),
      );
      assert.equal(
        await live.locator("#wave_nm").inputValue(),
        String(r.setup.wave_nm),
      );
      assert.equal(
        await live.locator("#separation_um").inputValue(),
        String(r.setup.centres_um),
      );
      assert.equal(await p.locator("#probe").isVisible(), !!r.prediction);
      if (r.prediction) {
        const same =
          JSON.stringify(r.setup) === JSON.stringify(profiles[0].setup);
        assert.equal(
          await p.locator("#curve polyline").count(),
          same && i !== 0 ? 2 : 1,
        );
        const points = await p
          .locator("#curve polyline")
          .last()
          .getAttribute("points");
        assert.equal(points.split(" ").length, r.prediction.length);
        assert(
          (await p.locator("#readout").textContent()).includes(
            r.prediction[299].toFixed(5),
          ),
        );
      } else {
        assert.equal(await p.locator("#curve svg").count(), 0);
        assert(
          (await p.locator("#legend").textContent()).includes(
            r.decision.reasons[0],
          ),
        );
      }
    }
    await p.selectOption("#subset", "unresolved");
    assert.equal(await p.locator("#cases button:visible").count(), 1);
    const file = p.waitForEvent("download");
    await p.click("#exportCase");
    const record = JSON.parse(
      require("node:fs").readFileSync(await (await file).path(), "utf8"),
    );
    assert.deepEqual(record.candidate, profiles[10]);
    await p.selectOption("#subset", "");
    for (const i of [0, 2, 1]) {
      await p.click('[data-index="' + i + '"]');
      assert((await p.locator("#premise").textContent()).length > 20);
      assert(await p.locator("#workspace").isHidden());
    }
    await p.click("#start");
    const manual = p.frameLocator("#lab");
    assert.equal(await manual.locator("#wave_nm").inputValue(), "532");
    assert.equal(await manual.locator("#distance_mm").inputValue(), "1800");
    assert.equal(await manual.locator("#target").inputValue(), "120");
    await p.click("#back");
    const lab = p.frameLocator("#lab"),
      res = p.frameLocator("#results");
    await p.getByRole("button", { name: "Design", exact: true }).click();
    assert.equal(await p.locator(".tile:visible").count(), 3);
    await p.locator("#filters button").first().click();
    for (let i = 0; i < 12; i++) {
      await p.locator(".tile").nth(i).click();
      const target = [
        "#assembly",
        "#studio",
        "#coupled",
        "#stage",
        "#trials",
        "#campaign",
        "dialog[open]",
        "#trace",
        "#list",
        "#rounds",
        "table",
        "#packet",
      ][i];
      await (i < 7 ? lab : res).locator(target).first().waitFor();
      if (process.env.SHOTS && [0, 2, 3, 9, 11].includes(i)) {
        await p.waitForTimeout(500);
        await p.screenshot({ path: "/tmp/tab" + i + ".png" });
      }
      if (i === 11) {
        const dl = p.waitForEvent("download");
        await res.locator("#packet").click();
        assert.equal((await dl).suggestedFilename(), "young-review.json");
      }
      await p.click("#back");
    }
    await p.setViewportSize({ width: 375, height: 810 });
    if (process.env.SHOTS) {
      await p.evaluate(() => window.scrollTo(0, 0));
      await p.screenshot({ path: "/tmp/mobile.png" });
    }
    assert(await p.evaluate(() => document.body.scrollWidth <= innerWidth));
    assert.deepEqual(errors, []);
  } finally {
    await b.close();
  }
})();
