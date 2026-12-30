// Local-only integration check. Pass a short authorized narration + background.
const pw = require("playwright-core"),
  path = require("node:path"),
  fs = require("node:fs"),
  { pathToFileURL } = require("node:url"),
  { execFileSync: exec } = require("node:child_process"),
  assert = require("node:assert/strict");
const engines = ["chrome", "firefox", "webkit"];
const [voice, bed] = process.argv.slice(2);
const url = (f) => pathToFileURL(path.resolve(f)).href;
async function run() {
  if (!voice || !bed)
    throw Error("Usage: node browser-check.cjs voice.wav background.wav");
  const dir = fs.mkdtempSync(path.join(require("node:os").tmpdir(), "studio-"));
  const browsers = [],
    clips = [];
  try {
    for (const name of engines) {
      const b = await (name === "chrome" ? pw.chromium : pw[name]).launch(
        name === "chrome" ? { channel: "chrome" } : {},
      );
      browsers.push(b);
    }
    await Promise.all(
      browsers.map(async (b, i) => {
        const p = await b.newPage({ acceptDownloads: true });
        p.setDefaultTimeout(30000);
        await p.goto(url(path.join(__dirname, "index.html")));
        await p.selectOption("#scene", "1");
        await p.click("#render");
        await p.waitForSelector("#save:visible");
        const dl = p.waitForEvent("download");
        await p.click("#save");
        const f = await dl;
        const file = path.join(
          dir,
          engines[i] + path.extname(f.suggestedFilename()),
        );
        await f.saveAs(file);
        await p.evaluate(async () => {
          const v = document.getElementById("preview");
          v.muted = true;
          await v.play();
        });
        await p.waitForFunction(
          () => document.getElementById("preview").currentTime > 0.25,
        );
        await p.close();
        const out = path.join(dir, engines[i] + "-final.mp4");
        const report = JSON.parse(
          exec("python3", [
            path.join(__dirname, "narration.py"),
            file,
            voice,
            out,
            "--background",
            bed,
            "--profile",
            "speech",
          ]).toString(),
        );
        assert(Math.abs(report.samples / 48000 - 12) < 0.5);
        console.log(
          engines[i],
          b.version(),
          path.extname(file),
          report.duration_gap,
        );
        clips[i] = url(out);
      }),
    );
    await Promise.all(
      browsers.map(async (b, i) => {
        const p = await b.newPage();
        await p.goto(url(path.join(__dirname, "index.html")));
        const passed = await p.evaluate(
          (urls) =>
            Promise.all(
              urls.map(
                (src) =>
                  new Promise((resolve) => {
                    const v = document.createElement("video");
                    document.body.append(v);
                    v.muted = true;
                    v.playsInline = true;
                    v.onended = () =>
                      resolve(
                        v.videoWidth === 540 &&
                          v.videoHeight === 960 &&
                          Math.abs(v.currentTime - 12) < 0.5,
                      );
                    v.onerror = () => resolve(false);
                    setTimeout(() => resolve(false), 30000);
                    v.src = src;
                    v.play().catch(() => resolve(false));
                  }),
              ),
            ),
          clips,
        );
        console.log(engines[i], passed);
        assert(passed.every(Boolean));
      }),
    );
  } finally {
    await Promise.all(browsers.map((b) => b.close()));
    fs.rmSync(dir, { recursive: true, force: true });
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
