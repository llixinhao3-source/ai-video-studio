"""Inspect the three pastel backgrounds of the default six-second demo only."""

import subprocess
import sys


def inspect(path):
    stamps = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "frame=pts_time", "-of", "csv=p=0", "-i", path,
    ], timeout=20).splitlines()
    pixels = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", path, "-map", "0:v:0",
        "-vf", "crop=64:64:32:32,scale=1:1", "-fps_mode", "passthrough",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
    ], timeout=20)
    if not stamps or len(pixels) != 3 * len(stamps):
        raise ValueError("未取得逐帧时间和颜色")
    changes = []
    for i, stamp in enumerate(stamps):
        r, g, b = pixels[i * 3 : i * 3 + 3]
        # Use relative channel differences to tolerate video range conversion.
        scene = 1 if r - b > 12 else 2 if g - r > 12 else 3 if b - g > 12 else 0
        if not changes or changes[-1][0] != scene:
            changes.append((scene, float(stamp)))
    return changes, len(stamps), float(stamps[-1])


if __name__ == "__main__":
    result, count, last = inspect(sys.argv[1])
    print("镜头与首帧时间", result, "帧数", count, "末帧时间", last)
    if [s for s, _ in result] != [1, 2, 3] or last < 5.6:
        sys.exit("默认样例画面顺序异常或缺少末段")
    if any(abs(t - goal) > 0.1 for (_, t), goal in zip(result, [0, 2.6, 3.8])):
        sys.exit("切镜与样例计划相差超过 100 毫秒")
