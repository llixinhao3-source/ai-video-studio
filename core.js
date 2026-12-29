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
