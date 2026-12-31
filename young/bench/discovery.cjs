const { chromium } = require("playwright-core");
const ch = require("@sparticuz/chromium");
const assert = require("node:assert/strict");
const fs = require("node:fs");
(async () => {
  const browser = await chromium.launch({
    args: ch.args.filter((x) => x !== "--disable-web-security"),
    executablePath: await ch.executablePath(),
    headless: true,
  });
  try {
    const page = await browser.newPage();
    page.on("pageerror", console.error);
    await page.goto("http://127.0.0.1:8731");
    await page.click("#discover");
    const response = page.waitForResponse(
      (r) => r.url().endsWith("/discovery"),
      { timeout: 110000 },
    );
    await page.click("#startDiscovery");
    const result = await response;
    if (!result.ok()) throw Error(await result.text());
    const download = page.waitForEvent("download");
    await page.getByRole("button", { name: "Export discovery" }).click();
    const file = "../../platform/workbench/evidence/discovery.json";
    await (await download).saveAs(file);
    const data = JSON.parse(fs.readFileSync(file, "utf8"));
    console.log(
      JSON.stringify({
        leader: data.leader,
        verdict: data.verdict,
        settings: data.history.map((x) => x.volts),
        holdout: data.holdout,
      }),
    );
    assert.equal(data.leader, "quadratic");
    assert.equal(data.verdict, "supported");
    assert.equal(data.runs.length, data.history.length + 2);
    for (const [i, row] of [...data.history, ...data.holdout].entries()) {
      const run = data.runs[i];
      assert.equal(run.plan.parameters.source.voltage, row.volts);
      assert.equal(run.result.traces.sensor.samples.at(-1)[1], row.simulated);
    }
    assert.match(
      await page.innerText("#discoveryResult"),
      /quadratic · supported/,
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
