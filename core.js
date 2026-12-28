function plan(s) {
  const lines = s
    .trim()
    .split(/\r?\n/)
    .map((x) => x.trim());
  if (lines.length !== 3 || lines.some((x) => !x || Array.from(x).length > 14))
    throw Error("需要三行，每行 1 到 14 字");
  return lines.map((text, i) => ({ text, start: i * 2, end: i * 2 + 2 }));
}
function frame(shots, t) {
  return shots.find((s) => s.start <= t && t < s.end) || shots[2];
}
