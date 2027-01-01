function plan(s, seconds = 2) {
  const lines = s
    .trim()
    .split(/\r?\n/)
    .map((x) => x.trim());
  if (
    ![2, 3, 4].includes(seconds) ||
    lines.length > 8 ||
    lines.some((x) => !x || Array.from(x).length > 14)
  )
    throw Error("需要 1 至 8 行，每行 1 到 14 字");
  return lines.map((text, i) => ({
    text,
    start: i * seconds,
    end: (i + 1) * seconds,
  }));
}
function frame(shots, t) {
  return shots.find((s) => s.start <= t && t < s.end) || shots.at(-1);
}

// One protected speech interval per shot. All constraints use integer ms.
function align(shots, input, minimum) {
  if (!input.trim()) return shots;
  const ranges = input.trim().split(/\s+/);
  if (ranges.length !== shots.length)
    throw Error("请为每个镜头填写一段时码，或清空时码恢复等长分镜");
  const total = Math.round(shots.at(-1).end * 1000);
  const cues = ranges.map((range, i) => {
    if (!/^\d{1,5}-\d{1,5}$/.test(range))
      throw Error(`第 ${i + 1} 镜请使用毫秒范围，如 100-1800`);
    const [start, end] = range.split("-").map(Number);
    if (start >= end || end > total)
      throw Error(`第 ${i + 1} 镜起止时间无效，整片为 ${total} 毫秒`);
    return { start, end };
  });
  // Reserve space for every remaining shot before placing the first cut.
  const cuts = [0],
    latest = [];
  latest[shots.length] = total;
  for (let i = shots.length - 1; i > 0; --i) {
    if (cues[i - 1].end > cues[i].start)
      throw Error(`第 ${i}、${i + 1} 镜口播重叠或顺序错误`);
    latest[i] = Math.min(cues[i].start, latest[i + 1] - minimum);
  }
  for (let i = 1; i < shots.length; ++i) {
    const earliest = Math.max(cuts[i - 1] + minimum, cues[i - 1].end);
    if (earliest > latest[i])
      throw Error(`每镜至少 ${minimum} 毫秒，请调整第 ${i} 镜附近的时码`);
    const target = shots[i].start * 1000;
    // If the original cut crosses speech, prefer the middle of the pause.
    const middle = Math.round((cues[i - 1].end + cues[i].start) / 2);
    const preferred =
      target <= cues[i - 1].end || target >= cues[i].start ? middle : target;
    cuts.push(Math.min(latest[i], Math.max(earliest, preferred)));
  }
  cuts.push(total);
  return shots.map(({ text }, i) => ({
    text,
    start: cuts[i] / 1000,
    end: cuts[i + 1] / 1000,
  }));
}

// Mean absolute RGB change. Ignore alpha, which is always opaque on the canvas.
function change(a, b) {
  let sum = 0;
  for (let i = 0; i < a.length; i += 4)
    sum +=
      Math.abs(a[i] - b[i]) +
      Math.abs(a[i + 1] - b[i + 1]) +
      Math.abs(a[i + 2] - b[i + 2]);
  return (sum * 4) / (3 * a.length);
}
function boundaries(changes, total, policy = rhythmPolicy) {
  const cuts = [0, total];
  for (const c of [...changes].sort((a, b) => b.score - a.score)) {
    if (c.score < policy.threshold) break;
    if (cuts.every((t) => Math.abs(t - c.time) >= policy.min)) {
      if (cuts.length > policy.maxShots)
        throw Error("超过 8 镜，请选取更短的参考片");
      cuts.push(c.time);
    }
  }
  return cuts.sort((a, b) => a - b);
}
function referencePlan(shots, ends) {
  if (!ends.trim()) return shots;
  const times = ends.trim().split(/\s+/);
  if (times.length !== shots.length)
    throw Error(
      "需要 " + times.length + " 行文案，当前 " + shots.length + " 行",
    );
  let last = 0;
  return shots.map(({ text }, i) => {
    const start = last;
    const end = Number(times[i]);
    if (
      !/^\d+$/.test(times[i]) ||
      end - start < rhythmPolicy.min ||
      end > rhythmPolicy.max
    )
      throw Error("结束时间须递增，每镜至少 800 毫秒，总长不超过 30 秒");
    last = end;
    return { text, start: start / 1000, end: end / 1000 };
  });
}
