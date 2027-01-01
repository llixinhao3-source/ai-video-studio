// The reference is decoded into a separate, low-resolution scratch canvas.
// Only the cut times are shared with the renderer.
function waitForFrame(video, event) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(fail, 8000);
    function clean() {
      clearTimeout(timer);
      video.removeEventListener(event, done);
      video.removeEventListener("error", fail);
    }
    function done() {
      clean();
      resolve();
    }
    function fail() {
      clean();
      reject(Error("参考片解码失败，请换用可定位的 MP4 或 WebM"));
    }
    video.addEventListener(event, done);
    video.addEventListener("error", fail);
  });
}

async function analyzeReference(file, progress) {
  const video = document.createElement("video");
  const url = URL.createObjectURL(file);
  video.muted = true;
  video.playsInline = true;
  video.preload = "auto";
  try {
    const ready = waitForFrame(video, "loadeddata");
    video.src = url;
    await ready;
    const total = Math.round(video.duration * 1000);
    if (
      !Number.isFinite(total) ||
      total < rhythmPolicy.min ||
      total > rhythmPolicy.max
    )
      throw Error("请选择有明确时长的 0.8 至 30 秒视频");
    const canvas = document.createElement("canvas");
    canvas.width = 32;
    canvas.height = 18;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    const scores = [];
    let previous;
    for (let time = 0; time < total; time += rhythmPolicy.step) {
      if (time) {
        const decoded = waitForFrame(video, "seeked");
        video.currentTime = time / 1000;
        await decoded;
        // On some decoders seeked precedes presentation of the new frame.
        // Allow a paint before sampling, but avoid hanging in a hidden tab.
        if (document.hidden) throw Error("请保持前台并重新分析");
        await new Promise((resolve) => {
          const timer = setTimeout(resolve, 100);
          requestAnimationFrame(() => {
            clearTimeout(timer);
            resolve();
          });
        });
      }
      ctx.drawImage(video, 0, 0, 32, 18);
      const pixels = ctx.getImageData(0, 0, 32, 18).data;
      if (previous) scores.push({ time, score: change(previous, pixels) });
      previous = pixels;
      progress(Math.floor((100 * time) / total));
    }
    return boundaries(scores, total).slice(1);
  } finally {
    video.removeAttribute("src");
    video.load();
    URL.revokeObjectURL(url);
  }
}
