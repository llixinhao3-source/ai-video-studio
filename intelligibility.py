"""Compare two encoded speech tracks to a time-aligned local reference."""

import subprocess
import sys

import numpy as np
from pystoi import stoi


def samples(path):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-i",
            path,
            "-map",
            "0:a:0",
            "-t",
            "61",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "f32le",
            "pipe:1",
        ]
    )
    return np.frombuffer(raw, dtype="<f4").astype(float)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("python3 intelligibility.py reference.wav baseline.mp4 speech.mp4")
    x = samples(sys.argv[1])
    if not 16000 <= len(x) <= 960000 or not np.any(x):
        sys.exit("Use a non-silent 1–60 second reference")
    for label, path in zip(("baseline", "speech"), sys.argv[2:]):
        y = samples(path)[: len(x)]
        if len(y) != len(x):
            sys.exit("Encoded audio shorter than reference")
        print(label, round(float(stoi(x, y, 16000)), 4))
