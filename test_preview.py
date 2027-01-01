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
