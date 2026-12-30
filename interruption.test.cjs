const { test } = require("node:test"),
  assert = require("node:assert/strict"),
  fs = require("node:fs"),
  vm = require("node:vm");
function start() {
  let clock = 0,
    cb,
    handler,
    stops = 0;
  const elements = {};
  const document = {
    hidden: false,
    getElementById(id) {
      return (elements[id] ??= {
        hidden: id === "save",
        value: "0",
        add() {},
        getContext() {
          return new Proxy({}, { get: () => () => {} });
        },
        captureStream() {
          return {
            getTracks: () => [
              {
                stop() {
                  stops++;
                },
              },
            ],
          };
        },
      });
    },
    addEventListener(_, fn) {
      handler = fn;
    },
    removeEventListener() {
      handler = null;
    },
  };
  class Recorder {
    start() {
      this.state = "recording";
    }
    stop() {
      this.state = "inactive";
      this.onstop();
    }
  }
  const ctx = vm.createContext({
    document,
    MediaRecorder: Recorder,
    Option: class {},
    performance: { now: () => clock },
    requestAnimationFrame(fn) {
      cb = fn;
    },
    cancelAnimationFrame() {
      cb = null;
    },
  });
  for (const file of ["business.js", "core.js", "app.js"])
    vm.runInContext(fs.readFileSync(__dirname + "/" + file, "utf8"), ctx);
  elements.copy.value = "保留这段草稿";
  elements.render.onclick();
  return {
    elements,
    hide() {
      document.hidden = true;
      handler();
    },
    stall() {
      clock += 1500;
      cb();
    },
    stops: () => stops,
  };
}
for (const key of ["hide", "stall"])
  test(key + " cancels and keeps draft", () => {
    const state = start();
    state[key]();
    const e = state.elements;
    assert.equal(state.stops(), 1);
    assert.equal(e.copy.value, "保留这段草稿");
    assert.equal(e.save.hidden, true);
    assert.equal(e.render.disabled, false);
    assert.match(e.status.textContent, /中断|停顿/);
  });
