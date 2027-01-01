from project_preview import render, digest
from PIL import Image
import unittest, tempfile
from pathlib import Path


class Preview(unittest.TestCase):
    def test_contract(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "source.png"
            out = Path(root) / "preview.mp4"
            Image.new("RGB", (80, 80), "olive").save(p)
            with self.assertRaises(ValueError):
                render(p, "wrong", ["一", "二", "三"], out)
            result = render(p, digest(p.read_bytes()), ["查看", "实拍", "样片"], out)
            self.assertEqual(result["seconds"], 15)
            self.assertEqual(result["sha256"], digest(out.read_bytes()))


class ShotReview(unittest.TestCase):
    def test_repair(self):
        import subprocess
        from shot_review import review, replace

        with tempfile.TemporaryDirectory() as tmp:
            approved, bad, out = [
                Path(tmp) / (n + ".mp4") for n in ("approved", "bad", "out")
            ]
            for path, effect in (
                (approved, "null"),
                (bad, "drawbox=color=black:t=fill:enable='between(n,133,136)'"),
            ):
                subprocess.run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-f",
                        "lavfi",
                        "-i",
                        "smptebars=size=180x320:rate=24:duration=15",
                        "-vf",
                        effect,
                        "-pix_fmt",
                        "yuv420p",
                        "-c:v",
                        "libx264",
                        "-qp",
                        "0",
                        str(path),
                    ],
                    check=True,
                )
            audit = review(bad, approved)
            self.assertEqual(audit["shots"][1]["blank"], [133, 134, 135, 136])
            self.assertEqual(audit["shots"][1]["mismatch"], 4)
            self.assertFalse(audit["ok"])
            with self.assertRaises(ValueError):
                replace(bad, approved, 1, out)
            fixed = replace(bad, approved, 2, out)
            self.assertTrue(fixed["ok"])
            self.assertEqual(fixed["unchanged_frames"], 240)
            with self.assertRaises(FileExistsError):
                replace(bad, approved, 2, out)
