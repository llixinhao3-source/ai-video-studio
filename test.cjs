const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const vm = require("node:vm");
const core = vm.createContext({});
vm.runInContext(fs.readFileSync(__dirname + "/business.js", "utf8"), core);
vm.runInContext(fs.readFileSync(__dirname + "/core.js", "utf8"), core);
test("boundary", () =>
  assert.equal(core.frame(core.plan("a\nb\nc"), 2).text, "b"));
test("reject blank shot", () => assert.throws(() => core.plan("a\n\nc")));
test("variable timeline", () => {
  const shots = core.plan("a\nb\nc\nd", 3);
  assert.equal(core.frame(shots, 9).text, "d");
  assert.equal(shots.at(-1).end, 12);
  assert.throws(() => core.plan("a", 0));
  assert.throws(() => core.plan(Array(9).fill("a").join("\n")));
});

const timed = (input, lines = "开场\n检查\n检查") =>
  core.align(core.plan(lines), input, 800);
test("keeps repeated lines separate and protects both ends", () => {
  const s = timed("100-2500\n2700-3700\n3900-5600");
  assert.deepEqual(Array.from(s, x => x.end), [2.6, 3.8, 6]);
  assert.equal(core.frame(s, 3.799), s[1]);
  assert.equal(core.frame(s, 3.8), s[2]);
});
test("reserve time for a short middle shot, without changing total length", () => {
  const s = timed("0-1100 2050-2100 2400-5800");
  assert.deepEqual(Array.from(s, x => x.end), [1.6, 2.4, 6]);
});
test("reject impossible schedules instead of silently clipping speech", () => {
  for (const invalid of [
    "0-900 800-2100 2200-5600", "0-500 550-900 1200-5800",
    "0-800 800-900 1000-6001", "100-100 2000-3000 4000-5500",
    "0-1800 1900-3300", "0-1.2 2000-3000 4000-5000",
  ]) assert.throws(() => timed(invalid));
});
test("empty schedule keeps presets and touching intervals are valid", () => {
  assert.equal(timed("  ")[0].end, 2);
  assert.equal(timed("0-2000", "介绍")[0].end, 2);
  assert.equal(timed("0-2300 2300-3400 3400-6000")[0].end, 2.3);
});
