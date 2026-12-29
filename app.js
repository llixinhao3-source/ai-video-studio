const $ = (id) => document.getElementById(id);

const screenCanvas = $("screen"),
  ctx = screenCanvas.getContext("2d");
let product = null;
function draw(shots, t) {
  const shot = frame(shots, t),
    p = (t - shot.start) / (shot.end - shot.start);
  ctx.fillStyle = ["#f8ecd4", "#cbe6d6", "#e3dcfa"][shots.indexOf(shot) % 3];
  ctx.fillRect(0, 0, 540, 960);
  ctx.save();
  ctx.translate(270, 430);
  ctx.scale(0.92 + 0.1 * p, 0.92 + 0.1 * p);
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
    product = await createImageBitmap(e.target.files[0]);
    refresh();
  }
};
$("render").onclick = () => {
  try {
    const shots = currentPlan(),
      duration = shots.at(-1).end,
      stream = screenCanvas.captureStream(30),
      rec = new MediaRecorder(stream),
      parts = [];
    $("save").hidden = $("preview").hidden = true;
    screenCanvas.hidden = false;
    rec.ondataavailable = (e) => parts.push(e.data);
    rec.onstop = () => {
      stream.getTracks().forEach((track) => track.stop());
      const url = URL.createObjectURL(new Blob(parts, { type: rec.mimeType }));
      $("preview").src = $("save").href = url;
      $("save").download =
        "spot." + (rec.mimeType.includes("mp4") ? "mp4" : "webm");
      $("save").hidden = $("preview").hidden = false;
      screenCanvas.hidden = true;
      $("scene").disabled =
        $("render").disabled =
        $("pic").disabled =
        $("copy").disabled =
          false;
      $("status").textContent = "录制完成";
    };
    rec.start();
    $("scene").disabled =
      $("render").disabled =
      $("pic").disabled =
      $("copy").disabled =
        true;
    const start = performance.now();
    function tick() {
      const t = (performance.now() - start) / 1000;
      if (t >= duration) {
        rec.stop();
        return;
      }
      draw(shots, t);
      $("status").textContent = t.toFixed(1) + " / " + duration + " s";
      requestAnimationFrame(tick);
    }
    tick();
  } catch (e) {
    $("status").textContent = e.message;
  }
};

function currentPlan() {
  return plan($("copy").value, presets[$("scene").value].seconds);
}
function refresh() {
  $("save").hidden = $("preview").hidden = true;
  $("screen").hidden = false;
  try {
    const shots = currentPlan();
    draw(shots, 0);
    $("status").textContent =
      shots.length + " 镜 · " + shots.at(-1).end + " 秒";
  } catch (e) {
    $("status").textContent = e.message;
  }
}
presets.forEach((item, i) => $("scene").add(new Option(item.title, i)));
$("scene").onchange = () => {
  $("copy").value = presets[$("scene").value].lines.join("\n");
  refresh();
};
$("copy").oninput = refresh;
$("scene").onchange();
