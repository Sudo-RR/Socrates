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
    assert(await p.evaluate(() => document.body.scrollWidth <= innerWidth));
    assert.deepEqual(errors, []);
  } finally {
    await b.close();
  }
})();
