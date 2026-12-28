const $ = (id) => document.getElementById(id);

const screenCanvas = $("screen"),
  ctx = screenCanvas.getContext("2d");
let product = null;
function draw(shots, t) {
  const shot = frame(shots, t),
    p = (t - shot.start) / 2;
  ctx.fillStyle = ["#f8ecd4", "#cbe6d6", "#e3dcfa"][shots.indexOf(shot)];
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
  ctx.fillText("COLLECTION   /   0" + (shots.indexOf(shot) + 1), 270, 117);
  ctx.font = "bold 55px sans-serif";
  ctx.fillText(shot.text, 270, 796, 470);
}
$("pic").onchange = async (e) => {
  if (e.target.files[0]) {
    product = await createImageBitmap(e.target.files[0]);
    draw(plan($("copy").defaultValue), 0);
  }
};
$("render").onclick = () => {
  try {
    const shots = plan($("copy").value),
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
      $("render").disabled = $("pic").disabled = $("copy").disabled = false;
      $("status").textContent = "录制完成";
    };
    rec.start();
    $("render").disabled = $("pic").disabled = $("copy").disabled = true;
    const start = performance.now();
    function tick() {
      const t = (performance.now() - start) / 1000;
      if (t >= 6) {
        rec.stop();
        return;
      }
      draw(shots, t);
      $("status").textContent = t.toFixed(1) + " / 6 s";
      requestAnimationFrame(tick);
    }
    tick();
  } catch (e) {
    $("status").textContent = e.message;
  }
};
draw(plan($("copy").value), 0);
