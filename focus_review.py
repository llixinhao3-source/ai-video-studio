"""Find sustained detail drops within a shot. Never edit or approve footage."""

import json
import statistics
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageStat
from shot_review import COUNT, N, P, probe, run

CONFIG = json.loads((Path(__file__).parent / "business/focus.json").read_text())


def inspect_shot(values, index, settings=CONFIG):
    if len(values) != N or index not in range(P["shots"]):
        raise ValueError("expected one full shot")
    margin = P["fade_margin"]
    scores = values[margin : N - margin]
    median = statistics.median(scores)
    if median < settings["min_median_detail"]:
        return dict(shot=index + 1, state="insufficient_detail", windows=[])
    threshold = median * settings["relative_floor"]
    windows = []
    start = None
    for i, score in enumerate([*scores, threshold], index * N + margin):
        if score < threshold:
            if start is None:
                start = i
        elif start is not None:
            if i - start >= settings["min_run_frames"]:
                windows.append(
                    dict(
                        first=start,
                        stop=i,
                        from_s=round(start / P["fps"], 3),
                        until_s=round(i / P["fps"], 3),
                    )
                )
            start = None
    return dict(
        shot=index + 1, state="review" if windows else "no_drop", windows=windows
    )


def detail(frame):
    box = tuple(
        round(r * frame.size[i % 2]) for i, r in enumerate(CONFIG["crop_fraction"])
    )
    crop = frame.crop(box)
    smooth = crop.filter(ImageFilter.GaussianBlur(1))
    return ImageStat.Stat(ImageChops.difference(crop, smooth)).mean[0]


def inspect_video(path):
    w, h = probe(path)
    width, height = CONFIG["analysis_width"], CONFIG["analysis_height"]
    if w * height != h * width:
        raise ValueError("expected a portrait 9:16 master")
    raw = run(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-i",
        str(path),
        "-vf",
        f"scale={width}:{height},format=gray",
        "-f",
        "rawvideo",
        "-",
    )
    size = width * height
    if len(raw) != COUNT * size:
        raise ValueError("incomplete decode")
    scores = [
        detail(Image.frombytes("L", (width, height), raw[i : i + size]))
        for i in range(0, len(raw), size)
    ]
    return [inspect_shot(scores[i : i + N], i // N) for i in range(0, COUNT, N)]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    print(json.dumps(inspect_video(parser.parse_args().video), indent=2))
