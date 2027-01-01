"""Word timestamps on the same timeline as decoded video frames."""

import subprocess


def transcript(path, model):
    import numpy as np
    from faster_whisper import WhisperModel

    data = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-i",
            str(path.resolve(strict=True)),
            "-vn",
            "-t",
            "30",
            "-af",
            "aresample=async=1:first_pts=0",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-f",
            "f32le",
            "-",
        ],
        timeout=45,
    )
    engine = WhisperModel(
        str(model),
        device="cpu",
        compute_type="int8",
        local_files_only=True,
        cpu_threads=4,
    )
    segments, _ = engine.transcribe(
        np.frombuffer(data, dtype="<f4").copy(),
        language="zh",
        word_timestamps=True,
        beam_size=3,
    )
    return [(round((w.start + w.end) * 500), w.word) for s in segments for w in s.words]
