"""Synthetic moving line chart, three softened spans, then a flat background."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from focus_review import inspect_shot, inspect_video
from shot_review import N, P, COUNT


def fixture(target):
    canvas = Image.new("L", (200, 320), 220)
    draw = ImageDraw.Draw(canvas)
    for x in range(8, 190, 8):
        draw.rectangle((x, 65, x + 3, 215), fill=35)
    blurred = canvas.filter(ImageFilter.GaussianBlur(4))
    frames = []
    for i in range(COUNT):
        offset = (i // 3) % 16
        src = blurred if 140 <= i < 146 or 166 <= i < 168 or 193 <= i < 202 else canvas
        frame = (
            src.crop((offset, 0, offset + 180, 320))
            if i < 2 * N
            else Image.new("L", (180, 320), 135)
        )
        frames.append(frame.tobytes())
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-s",
            "180x320",
            "-r",
            str(P["fps"]),
            "-i",
            "pipe:0",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            str(target),
        ],
        input=b"".join(frames),
        check=True,
        timeout=45,
    )


class Focus(unittest.TestCase):
    def test_encoded(self):
        with tempfile.TemporaryDirectory() as d:
            video = Path(d) / "chart.mp4"
            fixture(video)
            before = video.read_bytes()
            clean, soft, flat = inspect_video(video)
            self.assertEqual(before, video.read_bytes())
            self.assertEqual(clean["state"], "no_drop")
            self.assertEqual(soft["state"], "review")
            self.assertEqual(
                [(w["first"], w["stop"]) for w in soft["windows"]],
                [(140, 146), (193, 202)],
            )
            self.assertEqual(flat["state"], "insufficient_detail")

    def test_margins_short_and_last(self):
        m = P["fade_margin"]
        values = [15] * N
        values[:m] = [0] * m
        values[32:34] = [0, 0]
        values[-m - 3 :] = [0] * (m + 3)
        self.assertEqual(
            inspect_shot(values, 2)["windows"],
            [dict(first=350, stop=353, from_s=14.583, until_s=14.708)],
        )

    def test_limits(self):
        self.assertEqual(inspect_shot([5] * N, 0)["state"], "no_drop")
        self.assertEqual(inspect_shot([1] * N, 0)["state"], "insufficient_detail")
        with self.assertRaises(ValueError):
            inspect_shot([1], 1)
