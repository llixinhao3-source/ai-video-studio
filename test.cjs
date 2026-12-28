const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const vm = require("node:vm");
const core = vm.createContext({});
vm.runInContext(fs.readFileSync(__dirname + "/core.js", "utf8"), core);
test("boundary", () =>
  assert.equal(core.frame(core.plan("a\nb\nc"), 2).text, "b"));
test("reject blank shot", () => assert.throws(() => core.plan("a\n\nc")));
