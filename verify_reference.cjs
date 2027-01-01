// Run from the repository root with local Chrome, playwright-core and ffmpeg.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs"),
  path = require("node:path");
const { pathToFileURL } = require("node:url");

async function check() {
  const dir = fs.mkdtempSync(path.join(require("node:os").tmpdir(), "rhythm-"));
  const input = path.join(dir, "fixture.mp4"),
    output = path.join(dir, "export.webm");
  execFileSync("ffmpeg", [
    "-loglevel",
    "error",
    ...["red:1.5", "green:2.5", "blue:2"].flatMap((x) => {
      const [color, duration] = x.split(":");
      return [
        "-f",
        "lavfi",
        "-i",
        "color=" + color + ":s=160x96:r=30:d=" + duration,
      ];
    }),
    "-filter_complex",
    "[0:v][1:v][2:v]concat=n=3:v=1:a=0",
    "-c:v",
    "libx264",
    "-g",
    "10",
    input,
  ]);
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    const page = await browser.newPage({
      offline: true,
      viewport: { width: 390, height: 860 },
    });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(pathToFileURL(path.resolve("index.html")).href);
    await page.click("#rhythm summary");
    const old = await page.inputValue("#copy");
    await page.setInputFiles("#draft", "director-conflict.json");
    await page.waitForSelector("#draftBox");
    await page.click("#applyDraft");
    assert.equal(await page.inputValue("#copy"), old);
    await page.setInputFiles("#draft", "director-example.json");
    await page.waitForSelector("#assets");
    await page.setInputFiles("#assets", {
      name: "wrong.png",
      mimeType: "image/png",
      buffer: Buffer.from("not matched"),
    });
    await page.waitForFunction(() =>
      document.querySelector("#assetStatus").textContent.includes("没有匹配"),
    );
    assert.equal(await page.inputValue("#copy"), old);
    await page.setInputFiles("#draft", "storyboard-example.json");
    await page.waitForSelector("#draftText");
    assert.equal(await page.inputValue("#copy"), old);
    const draft = await page.inputValue("#draftText");
    await page.fill("#draftText", "甲\n\n丙");
    await page.click("#applyDraft");
    assert.equal(await page.inputValue("#copy"), old);
    await page.fill("#draftText", draft);
    await page.click("#applyDraft");
    assert.equal(await page.inputValue("#copy"), draft);
    assert.equal(await page.inputValue("#ends"), "2000 4000 6000");
    await page.setInputFiles("#draft", {
      name: "invalid.json",
      mimeType: "application/json",
      buffer: Buffer.from("{}"),
    });
    await page.waitForFunction(() =>
      document.querySelector("#draftStatus").textContent.includes("无效"),
    );
    assert.equal(await page.inputValue("#copy"), draft);
    await page.setInputFiles("#reference", input);
    await page.waitForFunction(
      () => document.querySelector("#analysis").textContent.includes("建议"),
      null,
      { timeout: 20000 },
    );
    const times = (await page.inputValue("#ends")).split(" ").map(Number);
    assert.equal(times.length, 3, "Detected endpoints: " + times.join(", "));
    for (const [i, n] of [1500, 4000, 6000].entries())
      assert.ok(Math.abs(times[i] - n) <= 100);
    await page.fill("#copy", "甲\n乙");
    assert.ok(await page.isDisabled("#render"));
    await page.fill("#copy", "参观须知\n请按路线行走\n感谢配合");
    for (const width of [1280, 390, 320]) {
      await page.setViewportSize({ width, height: 1050 });
      assert.ok(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      );
      if (process.env.CAPTURE_DIR)
        await page.screenshot({
          path: path.join(process.env.CAPTURE_DIR, "rhythm-" + width + ".png"),
          fullPage: true,
        });
    }
    await page.click("#render");
    await page.waitForSelector("#save:visible", { timeout: 15000 });
    const pending = page.waitForEvent("download");
    await page.click("#save");
    await (await pending).saveAs(output);
    if (process.env.CAPTURE_DIR)
      fs.copyFileSync(
        output,
        path.join(process.env.CAPTURE_DIR, "rhythm.webm"),
      );
    const report = JSON.parse(
      execFileSync(
        "python3",
        [
          "-c",
          `import sys,json
from check_cuts import inspect
print(json.dumps(inspect(sys.argv[1])))`,
          output,
        ],
        { encoding: "utf8" },
      ),
    );
    const [changes, count, last] = report;
    assert.deepEqual(
      changes.map((r) => r[0]),
      [1, 2, 3],
    );
    for (const [i, n] of [0, ...times.slice(0, -1)].entries())
      assert.ok(Math.abs(changes[i][1] * 1000 - n) <= 100);
    assert.ok(last > 5.7);
    await page.click("#clearRef");
    assert.equal(await page.inputValue("#ends"), "");
    assert.deepEqual(errors, []);
    console.log(
      JSON.stringify(
        {
          source_ms: [1500, 4000, 6000],
          detected_ms: times,
          export_frames: count,
          export_starts_seconds: changes.map((r) => r[1]),
          last_frame_seconds: last,
        },
        null,
        2,
      ),
    );
  } finally {
    await browser.close();
    fs.rmSync(dir, { recursive: true, force: true });
  }
}
check().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
