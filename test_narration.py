import random
import subprocess
import tempfile
import unittest
import wave
from array import array
from pathlib import Path

from narration import POLICY, mix, render


class Audio(unittest.TestCase):
    def test_quiet_phrase_limits_background(self):
        voice = [0.5] * 4800 + [0.025] * 4800
        bed = [0.2] * 9600
        out, r = mix(voice, bed, len(bed), POLICY["speech"])
        self.assertEqual(r["peak_limited_gain"], 0.25)
        self.assertAlmostEqual(r["applied_gain"], 0.025 / 0.2 * 10 ** (-15 / 20))
        self.assertAlmostEqual(out[-1] - 0.025, 0.025 * 10 ** (-15 / 20))

    def test_pause_is_not_a_quiet_phrase(self):
        voice = [0] * 4800 + [0.4] * 4800
        _, r = mix(voice, [0.1] * 9600, 9600, POLICY["speech"])
        self.assertEqual(r["applied_gain"], 0.25)
        out, _ = mix(voice, [], 9600, POLICY["speech"])
        self.assertAlmostEqual(out[-1], 0.4)

    def test_keep_voice(self):
        out, r = mix([0.8, -0.8], [0.8, -0.8], 2, POLICY["training"])
        self.assertAlmostEqual(r["applied_gain"], 0.1)
        self.assertAlmostEqual(out[0], 0.88)
        self.assertAlmostEqual(out[1], -0.88)

    def test_pad_and_trim(self):
        a, _ = mix([0.5], [0, 0.2, 0.2, 0.9], 3, POLICY["training"])
        self.assertAlmostEqual(a[1], 0.05)
        self.assertEqual(len(a), 3)
        b, _ = mix([0.5], [], 3, POLICY["training"])
        self.assertEqual(list(b), [0.5, 0, 0])

    def test_refuse(self):
        for voice in ([], [0], [0.2, 0.1], [0.99], [float("nan")]):
            with self.subTest(voice=voice), self.assertRaises(ValueError):
                mix(voice, [], 1, POLICY["training"])

    def test_export(self):
        self.export_case(False)

    def test_webm_without_duration(self):
        self.export_case(True)

    def export_case(self, live):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            video, voice, bed, out = [
                folder / k for k in ("sample.webm", "a.wav", "b.wav", "clip.mp4")
            ]
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=teal:s=180x320:r=30:d=2",
                    "-c:v",
                    "libvpx-vp9",
                    *(["-live", "1"] if live else []),
                    str(video),
                ],
                check=True,
            )
            rng = random.Random(42)
            for path, rate, seconds in [(voice, 16000, 1), (bed, 44100, 3)]:
                with wave.open(str(path), "wb") as f:
                    f.setparams((1, 2, rate, 0, "NONE", "NONE"))
                    f.writeframes(
                        array(
                            "h",
                            (rng.randint(-6000, 6000) for _ in range(rate * seconds)),
                        ).tobytes()
                    )
            with self.assertRaisesRegex(ValueError, "长于"):
                render(video, bed, out)
            self.assertFalse(out.exists())
            result = render(video, voice, out, bed)
            self.assertEqual(result["samples"], 96000)
            self.assertEqual(result["sample_rate"], 48000)
            self.assertLessEqual(result["duration_gap"], 0.05)
            self.assertTrue(0 < result["decoded_peak"] < 1)
            with self.assertRaises(ValueError):
                render(video, voice, out)
            with self.assertRaisesRegex(ValueError, "静音视频"):
                render(out, voice, folder / "second.mp4")
