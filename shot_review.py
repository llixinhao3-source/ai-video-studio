"""Inspect the studio's silent master. Replacement outputs are lossless review copies."""

import argparse, hashlib, json, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

P = json.loads((Path(__file__).parent / "business/shot_review.json").read_text())
N = P["frames_per_shot"]
COUNT = P["shots"] * N


def run(*args):
    return subprocess.check_output(args, timeout=100)


def probe(path):
    data = json.loads(
        run(
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,width,height,pix_fmt,avg_frame_rate,duration:frame=best_effort_timestamp_time",
            "-of",
            "json",
            str(path),
        )
    )
    if len(data["streams"]) != 1:
        raise ValueError("silent single track required")
    s = data["streams"][0]
    frames = data.get("frames", [])
    if (
        s["codec_type"] != "video"
        or s["pix_fmt"] != "yuv420p"
        or s["width"] * s["height"] > 3840 * 2160
        or len(frames) != COUNT
        or abs(float(s["duration"]) - COUNT / P["fps"]) > 0.01
        or any(
            abs(float(f["best_effort_timestamp_time"]) - i / P["fps"]) > 0.001
            for i, f in enumerate(frames)
        )
    ):
        raise ValueError("expected a 15 s, 24 fps, YUV420p studio master")
    return s["width"], s["height"]


def decode(path):
    return run(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-i",
        str(path),
        "-vf",
        f"scale={P['width']}:{P['height']},format=gray",
        "-f",
        "rawvideo",
        "-",
    )


def frames(path):
    data = run(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-i",
        str(path),
        "-f",
        "framehash",
        "-hash",
        "sha256",
        "-",
    )
    rows = [
        line.split(b",")[-1].strip()
        for line in data.splitlines()
        if not line.startswith(b"#")
    ]
    if len(rows) != COUNT:
        raise ValueError("frame count")
    return rows


def review(path, approved=None, fade=False):
    size = probe(path)
    if approved and probe(approved) != size:
        raise ValueError("different frame sizes")
    raw = decode(path)
    ref = frames(approved) if approved else None
    current = frames(path) if approved else None
    dims = (P["width"], P["height"])
    length = dims[0] * dims[1]
    if len(raw) != COUNT * length:
        raise ValueError("unexpected decode")
    previous = None
    shots = []
    for i in range(COUNT):
        offset = i % N
        if not offset:
            shot = dict(
                shot=i // N + 1,
                start=i / P["fps"],
                blank=[],
                cuts=[],
                mismatch=0,
                mean_luma=0,
            )
            shots.append(shot)
        frame = Image.frombytes("L", dims, raw[i * length : (i + 1) * length])
        stat = ImageStat.Stat(frame)
        shot["mean_luma"] += stat.mean[0] / N
        low, high = frame.getextrema()
        margin = P["fade_margin"] if fade else 0
        if margin <= offset < N - margin:
            if high - low < P["min_range"]:
                shot["blank"].append(i)
            if (
                offset > margin
                and ImageStat.Stat(ImageChops.difference(previous, frame)).mean[0]
                > P["scene_delta"]
            ):
                shot["cuts"].append(i)
        if ref and current[i] != ref[i]:
            shot["mismatch"] += 1
        previous = frame
    for shot in shots:
        shot["mean_luma"] = round(shot["mean_luma"], 2)
        shot["ok"] = not (shot["blank"] or shot["cuts"] or shot["mismatch"])
    return dict(
        sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        frames=COUNT,
        compared=bool(approved),
        shots=shots,
        ok=all(s["ok"] for s in shots),
    )


def replace(path, approved, number, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    if not 1 <= number <= P["shots"] or probe(path) != probe(approved):
        raise ValueError("invalid shot or dimensions")
    first = (number - 1) * N
    last = first + N
    original, donor = frames(path), frames(approved)
    if original[first:last] == donor[first:last]:
        raise ValueError("no change")
    graph = []
    for i in range(P["shots"]):
        graph.append(
            f"[{int(i == number - 1)}:v]trim=start_frame={i * N}:end_frame={(i + 1) * N},setpts=PTS-STARTPTS[v{i}]"
        )
    graph.append(
        "".join(f"[v{i}]" for i in range(P["shots"]))
        + f"concat=n={P['shots']}:v=1:a=0[out]"
    )
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        target = Path(tmp) / "review.mp4"
        run(
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-i",
            str(path),
            "-i",
            str(approved),
            "-filter_complex",
            ";".join(graph),
            "-map",
            "[out]",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "ultrafast",
            "-qp",
            "0",
            "-an",
            str(target),
        )
        if frames(target) != original[:first] + donor[first:last] + original[last:]:
            raise ValueError("unexpected pixel change")
        result = review(target, approved)
        if not result["shots"][number - 1]["ok"]:
            raise ValueError("replacement failed review")
        output.hardlink_to(target)
    return dict(result, replaced=number, unchanged_frames=COUNT - N)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("video", type=Path)
    cli.add_argument("--approved", type=Path)
    cli.add_argument("--replace", type=int)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--fade", action="store_true")
    a = cli.parse_args()
    if a.replace is not None:
        if not a.approved or not a.output or a.fade:
            cli.error("replacement requires an approved plain master and a new output")
        result = replace(a.video, a.approved, a.replace, a.output)
    else:
        result = review(a.video, a.approved, a.fade)
    print(json.dumps(result, indent=2))
