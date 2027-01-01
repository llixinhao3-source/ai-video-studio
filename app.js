const $ = (id) => document.getElementById(id);

const screenCanvas = $("screen"),
  ctx = screenCanvas.getContext("2d");
let shotImages = [],
  defaultImage = null,
  analyzing = false;
function draw(shots, t) {
  const shot = frame(shots, t),
    p = (t - shot.start) / (shot.end - shot.start);
  ctx.fillStyle = ["#f8ecd4", "#cbe6d6", "#e3dcfa"][shots.indexOf(shot) % 3];
  ctx.fillRect(0, 0, 540, 960);
  ctx.save();
  ctx.translate(270, 430);
  ctx.scale(0.92 + 0.1 * p, 0.92 + 0.1 * p);
  const product = shotImages[shots.indexOf(shot)] || defaultImage;
  if (product) {
    const k = 440 / Math.max(product.width, product.height);
    ctx.drawImage(
      product,
      (-product.width * k) / 2,
      (-product.height * k) / 2,
      product.width * k,
      product.height * k,
    );
  } else {
    ctx.lineWidth = 55;
    ctx.strokeStyle = "#207464";
    ctx.beginPath();
    ctx.arc(0, 0, 151, 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.restore();
  ctx.fillStyle = "#103331";
  ctx.textAlign = "center";
  ctx.font = "21px monospace";
  ctx.fillText("SCENE   /   0" + (shots.indexOf(shot) + 1), 270, 117);
  ctx.font = "bold 55px sans-serif";
  ctx.fillText(shot.text, 270, 796, 470);
}
$("pic").onchange = async (e) => {
  if (e.target.files[0]) {
    defaultImage = await createImageBitmap(e.target.files[0]);
    shotImages = [];
    refresh();
  }
};
$("render").onclick = () => {
  let stream,
    rec,
    frameId,
    aborted = false;
  function unlock() {
    cancelAnimationFrame(frameId);
    document.removeEventListener("visibilitychange", checkVisibility);
    stream?.getTracks().forEach((track) => track.stop());
    for (const id of [
      "scene",
      "render",
      "pic",
      "copy",
      "cues",
      "reference",
      "ends",
      "clearRef",
      "draft",
      "applyDraft",
      "draftText",
      "assets",
    ])
      $(id).disabled = false;
  }
  function abort(message) {
    if (aborted) return;
    aborted = true;
    if (rec?.state === "recording") rec.stop();
    unlock();
    $("status").textContent = message;
  }
  function checkVisibility() {
    if (document.hidden)
      abort("录制已中断，已保留文案和配图。请保持前台并重新生成。");
  }
  try {
    if (document.hidden) throw Error("请在前台开始录制");
    const shots = currentPlan(),
      duration = shots.at(-1).end;
    stream = screenCanvas.captureStream(30);
    rec = new MediaRecorder(stream);
    const parts = [];
    $("save").hidden = $("preview").hidden = true;
    screenCanvas.hidden = false;
    rec.ondataavailable = (e) => {
      if (e.data.size) parts.push(e.data);
    };
    rec.onerror = () => abort("浏览器录制失败，请重新生成");
    rec.onstop = () => {
      if (aborted) return;
      unlock();
      if (!parts.length) return abort("未捕获画面，请重新生成");
      if ($("save").href.startsWith("blob:"))
        URL.revokeObjectURL($("save").href);
      const url = URL.createObjectURL(new Blob(parts, { type: rec.mimeType }));
      $("preview").src = $("save").href = url;
      $("save").download =
        "spot." + (rec.mimeType.includes("mp4") ? "mp4" : "webm");
      $("save").hidden = $("preview").hidden = false;
      screenCanvas.hidden = true;
      $("status").textContent = "录制完成";
    };
    rec.start();
    document.addEventListener("visibilitychange", checkVisibility);
    $("reference").disabled =
      $("ends").disabled =
      $("draft").disabled =
      $("assets").disabled =
      $("draftText").disabled =
      $("applyDraft").disabled =
      $("clearRef").disabled =
      $("scene").disabled =
      $("render").disabled =
      $("pic").disabled =
      $("cues").disabled =
      $("copy").disabled =
        true;
    const start = performance.now();
    let last = start;
    function tick() {
      if (aborted) return;
      const now = performance.now();
      if (now - last > 1000)
        return abort("画面停顿超过一秒，请关闭占用资源的程序后重试");
      last = now;
      const t = (performance.now() - start) / 1000;
      if (t >= duration) {
        rec.stop();
        return;
      }
      draw(shots, t);
      $("status").textContent = t.toFixed(1) + " / " + duration + " s";
      frameId = requestAnimationFrame(tick);
    }
    tick();
  } catch (e) {
    abort(e.message);
  }
};

function currentPlan() {
  const shots = plan($("copy").value, presets[$("scene").value].seconds);
  return align(
    referencePlan(shots, $("ends").value),
    $("cues").value,
    minimumShotMs,
  );
}
function refresh() {
  $("save").hidden = $("preview").hidden = true;
  $("screen").hidden = false;
  $("timeline").textContent = "";
  $("render").disabled = true;
  try {
    const shots = currentPlan();
    draw(shots, 0);
    $("render").disabled = analyzing;
    $("timeline").textContent = shots
      .map((s, i) => `第 ${i + 1} 镜 ${s.start}–${s.end} 秒`)
      .join(" · ");
    $("status").textContent =
      shots.length + " 镜 · " + shots.at(-1).end + " 秒";
  } catch (e) {
    $("timeline").textContent = $("status").textContent = e.message;
  }
}
presets.forEach((item, i) => $("scene").add(new Option(item.title, i)));
$("scene").onchange = () => {
  $("cues").value = "";
  resetReference();
  $("copy").value = presets[$("scene").value].lines.join("\n");
  refresh();
};
$("cues").oninput = refresh;
$("copy").oninput = () => {
  if (
    shotImages.length &&
    $("copy").value.trim().split(/\r?\n/).length !== shotImages.length
  ) {
    shotImages = [];
    $("analysis").textContent = "镜头数已改变，恢复通用配图。";
  }
  refresh();
};
function resetReference() {
  shotImages = [];
  clearDraft();
  $("ends").value = $("reference").value = $("analysis").textContent = "";
}
$("clearRef").onclick = () => {
  resetReference();
  refresh();
};
$("ends").oninput = () => {
  $("analysis").textContent = "手动调整后请核对分镜。口播时码优先。";
  refresh();
};
$("reference").onchange = async () => {
  const file = $("reference").files[0];
  if (!file) return;
  analyzing = true;
  const controls = [
    "scene",
    "copy",
    "pic",
    "cues",
    "reference",
    "clearRef",
    "draft",
    "applyDraft",
    "draftText",
    "assets",
    "ends",
    "render",
  ];
  for (const id of controls) $(id).disabled = true;
  try {
    const cuts = await analyzeReference(file, (p) => {
      $("analysis").textContent = "本地分析 " + p + "%";
    });
    shotImages = [];
    clearDraft();
    $("ends").value = cuts.join(" ");
    $("analysis").textContent =
      "建议 " + cuts.length + " 镜，请核对文案和时间。口播时码优先。";
  } catch (error) {
    $("analysis").textContent = error.message + "。保留上次节奏。";
  } finally {
    analyzing = false;
    $("reference").value = "";
    for (const id of controls) $(id).disabled = false;
    refresh();
  }
};

let draftEnds = "",
  draftVersion = 0;
let expected = [],
  pending = [],
  assetVersion = 0,
  loadingAssets = false;
function clearDraft() {
  expected = [];
  pending = [];
  assetVersion++;
  loadingAssets = false;
  $("assetBox").hidden = true;
  $("assets").value = "";
  $("applyDraft").textContent = "替换文案和节奏";
  draftVersion++;
  $("draftBox").hidden = true;
  draftEnds =
    $("draftText").value =
    $("draftStatus").textContent =
    $("draft").value =
      "";
}
$("draft").onchange = async () => {
  const file = $("draft").files[0];
  if (!file) return;
  clearDraft();
  const version = draftVersion;
  try {
    if (file.size > 32768) throw Error();
    const data = JSON.parse(await file.text());
    if (version !== draftVersion) return;
    const shots = data.shots;
    if (
      ![3, 4].includes(data.version) ||
      !Array.isArray(shots) ||
      !shots.length ||
      shots.length > 8 ||
      shots.some(
        (s) =>
          !Number.isInteger(s.end) ||
          typeof s.text !== "string" ||
          /[\r\n]/.test(s.text) ||
          Array.from(s.text).length > 14,
      )
    )
      throw Error();
    const ends = shots.map((s) => s.end).join(" ");
    referencePlan(shots, ends);
    expected = shots.map((s) => (data.version === 4 && s.asset) || null);
    if (expected.some(Boolean)) {
      if (
        expected.some(
          (k) => k && (typeof k !== "string" || !/^[a-f0-9]{64}$/.test(k)),
        )
      )
        throw Error();
      $("assetBox").hidden = false;
      $("assetStatus").textContent =
        "选择分析时使用的原图，按内容匹配。跳过则沿用通用配图。";
    }
    draftEnds = ends;
    $("draftText").value = shots.map((s) => s.text).join("\n");
    $("draftBox").hidden = false;
    $("draftStatus").textContent =
      "各镜结束时间（秒） " +
      shots.map((s) => s.end / 1000).join(" · ") +
      "。请核对文案，原口播时码将保留。";
    if (data.version === 4)
      $("draftStatus").textContent +=
        "\n" +
        shots
          .map(
            (s, i) =>
              "第" +
              (i + 1) +
              "镜 · " +
              ({ draft: "生成草稿", transcript: "沿用口播", review: "请补写" }[
                s.status
              ] || "请核对") +
              " · " +
              String(s.speech || "未识别口播").slice(0, 60),
          )
          .join("\n");
  } catch {
    if (version === draftVersion)
      $("draftStatus").textContent =
        "脚本格式或时码无效，请选择 V3 或 V4 JSON。原稿已保留。";
  }
};
$("assets").onchange = async () => {
  const token = ++assetVersion;
  pending = [];
  loadingAssets = true;
  $("assetStatus").textContent = "正在核对图片…";
  $("applyDraft").textContent = "替换文案和节奏";
  try {
    const files = [...$("assets").files];
    if (files.length > 16) throw Error();
    const known = new Map();
    for (const file of files) {
      if (
        file.size > 20 * 1024 * 1024 ||
        !["image/jpeg", "image/png"].includes(file.type)
      )
        throw Error();
      const hash = Array.from(
        new Uint8Array(
          await crypto.subtle.digest("SHA-256", await file.arrayBuffer()),
        ),
        (x) => x.toString(16).padStart(2, "0"),
      ).join("");
      if (expected.includes(hash))
        known.set(hash, { file, image: await createImageBitmap(file) });
    }
    if (token !== assetVersion) return;
    pending = expected.map((k) => known.get(k)?.image);
    $("assetStatus").textContent = expected
      .map(
        (k, i) =>
          "第" + (i + 1) + "镜 · " + (known.get(k)?.file.name || "通用配图"),
      )
      .join("\n");
    if (pending.some(Boolean))
      $("applyDraft").textContent = "应用文案、节奏和匹配配图";
    else $("assetStatus").textContent = "没有匹配的原图，继续将沿用通用配图。";
  } catch {
    if (token === assetVersion)
      $("assetStatus").textContent =
        "无法核对，请选择最多16张、每张20 MB以内的 PNG 或 JPEG。";
  } finally {
    if (token === assetVersion) loadingAssets = false;
  }
};
$("applyDraft").onclick = () => {
  if (loadingAssets) return;
  if (!draftEnds || analyzing || $("copy").disabled) return;
  try {
    const text = $("draftText").value;
    const shots = referencePlan(plan(text), draftEnds);
    align(shots, $("cues").value, minimumShotMs);
    shotImages = pending;
    $("copy").value = text.trim();
    $("ends").value = draftEnds;
    clearDraft();
    $("analysis").textContent = "已应用脚本，请核对口播和最终时间。";
    refresh();
  } catch (e) {
    $("draftStatus").textContent = e.message + "。原稿已保留。";
  }
};
$("scene").onchange();
