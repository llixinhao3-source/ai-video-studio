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
