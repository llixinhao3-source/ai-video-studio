"""Add local narration to a silent clip. No network or model required."""

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from array import array
from pathlib import Path

RATE = 48000
MAX_SECONDS = 60
POLICY = json.loads(Path(__file__).with_name("audio-policy.json").read_text())


def run(cmd, data=None):
    return subprocess.run(
        cmd, input=data, stdout=subprocess.PIPE, check=True, timeout=120
    ).stdout


def probe(path):
    if not path.is_file():
        raise ValueError("请选择本地媒体文件")
    return json.loads(
        run(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-show_entries",
                "stream=codec_type,sample_rate,duration:format=duration",
                "-of",
                "json",
                str(path.resolve()),
            ]
        )
    )


def duration(path):
    meta = probe(path)
    tracks = meta["streams"]
    if [t["codec_type"] for t in tracks] != ["video"]:
        raise ValueError("需要单路静音视频，避免覆盖已有声音")
    seconds = float(tracks[0].get("duration") or meta["format"].get("duration", 0))
    if not seconds:
        # Streaming WebM can omit the container duration.
        packets = json.loads(
            run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-protocol_whitelist",
                    "file",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "packet=pts_time,duration_time",
                    "-of",
                    "json",
                    str(path.resolve()),
                ]
            )
        ).get("packets", [])
        times = sorted(
            (float(p["pts_time"]), float(p.get("duration_time", 0)))
            for p in packets
            if "pts_time" in p
        )
        if len(times) > 1:
            last, span = times[-1]
            seconds = round(last - times[0][0] + (span or last - times[-2][0]), 6)
    if not 0 < seconds <= MAX_SECONDS:
        raise ValueError("短片须有有效时长且不超过 60 秒")
    return seconds


def decode(path):
    raw = run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-protocol_whitelist",
            "file",
            "-i",
            str(path.resolve()),
            "-map",
            "0:a:0",
            "-t",
            str(MAX_SECONDS + 1),
            "-ac",
            "1",
            "-ar",
            str(RATE),
            "-f",
            "f32le",
            "pipe:1",
        ]
    )
    samples = array("f", raw)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


def peak(samples):
    if not all(map(math.isfinite, samples)):
        raise ValueError("无效音频采样")
    return max(map(abs, samples), default=0.0)


def speech_cap(voice, bed, gain, margin):
    """Conservative constant gain over active 100 ms windows, not a speech detector."""
    if not 0 <= margin <= 40:
        raise ValueError("口播余量须在 0 至 40 dB 之间")
    factor = 10 ** (-margin / 20)
    window = RATE // 10
    for i in range(0, min(len(voice), len(bed)), window):
        end = min(i + window, len(voice), len(bed))
        v = sum(x * x for x in voice[i:end])
        b = sum(x * x for x in bed[i:end])
        if v >= (end - i) * 0.0001 and b > 0:
            gain = min(gain, math.sqrt(v / b) * factor)
    return gain


def mix(voice, bed, n, policy):
    limit, gain = policy["peak_limit"], policy["background_gain"]
    if not 0 < limit < 1 or not 0 <= gain <= 1:
        raise ValueError("音量配置超出范围")
    if len(voice) > n:
        raise ValueError("口播长于视频，请先延长分镜或缩短口播")
    vp = peak(voice)
    if vp == 0:
        raise ValueError("口播为空或全静音")
    if vp > limit:
        raise ValueError("口播自身峰值超出预留上限，请先降低口播音量")
    bed = bed[:n]
    bp = peak(bed)
    # For every sample |v + g*b| <= peak(v) + g*peak(b).
    safe = min(gain, (limit - vp) / bp) if bp else gain
    peak_gain = safe
    if "margin_db" in policy:
        safe = speech_cap(voice, bed, safe, policy["margin_db"])
    audio = array("f", voice)
    audio.extend(array("f", [0]) * (n - len(audio)))
    for i, x in enumerate(bed):
        audio[i] += safe * x
    report = {
        "voice_seconds": len(voice) / RATE,
        "requested_gain": gain,
        "peak_limited_gain": peak_gain,
        "applied_gain": safe,
        "voice_peak": vp,
        "background_peak": bp,
        "mixed_peak": peak(audio),
        "samples": n,
    }
    return audio, report


def render(video, voice, output, background=None, profile="training"):
    if output.suffix.lower() != ".mp4" or output.exists():
        raise ValueError("请选择不存在的 MP4 输出文件")
    n = round(duration(video) * RATE)
    for path in (voice, background):
        if path is not None and not path.is_file():
            raise ValueError("找不到本地音频文件")
    audio, report = mix(
        decode(voice), decode(background) if background else [], n, POLICY[profile]
    )
    if sys.byteorder != "little":
        audio.byteswap()
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        target = Path(tmp) / "preview.mp4"
        run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-protocol_whitelist",
                "file",
                "-i",
                str(video.resolve()),
                "-f",
                "f32le",
                "-ar",
                str(RATE),
                "-ac",
                "1",
                "-i",
                "pipe:0",
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "18",
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                "-movflags",
                "+faststart",
                str(target),
            ],
            audio.tobytes(),
        )
        streams = probe(target)["streams"]
        v, a = streams
        if (
            v["codec_type"] != "video"
            or a["codec_type"] != "audio"
            or int(a["sample_rate"]) != RATE
        ):
            raise ValueError("输出轨道异常")
        gap = abs(float(v["duration"]) - float(a["duration"]))
        measured = peak(decode(target))
        if (
            gap > 0.05
            or abs(float(v["duration"]) - n / RATE) > 0.05
            or not 0 < measured < 1
        ):
            raise ValueError("成片时长或解码峰值异常，请检查源文件与预留余量")
        report.update(
            profile=profile, decoded_peak=measured, duration_gap=gap, sample_rate=RATE
        )
        os.link(target, output)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("video", "voice", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--background", type=Path)
    p.add_argument("--profile", choices=POLICY, default="training")
    try:
        print(json.dumps(render(**vars(p.parse_args())), indent=2))
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        p.exit(1, f"无法导出 · {e}\n")
