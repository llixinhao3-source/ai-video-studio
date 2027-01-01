import unittest, json
from pathlib import Path
from storyboard import compose, boundaries


class Storyboard(unittest.TestCase):
    def test_cuts(self):
        self.assertEqual(boundaries([1] * 19, 2000), [800, 2000])
        with self.assertRaises(ValueError):
            boundaries([], 799)
        with self.assertRaises(ValueError):
            boundaries([1] * 90, 9200)

    def test_abstain(self):
        for scores, sim, votes in [
            ([0.51, 0.49], 0.4, [0] * 3),
            ([0.9, 0.1], 0.12, [0] * 3),
            ([0.9, 0.1], 0.4, [0, 1, 1]),
        ]:
            self.assertEqual(compose(800, scores, [sim, 0], votes)["text"], "")

    def test_evidence(self):
        shots = json.loads(Path("storyboard-example.json").read_text())["shots"]
        self.assertEqual(
            [(s["label"], s["end"]) for s in shots],
            [("coffee", 2000), ("cat", 4000), ("rocket", 6000)],
        )
        self.assertEqual(
            json.loads(Path("storyboard-control.json").read_text())["shots"][0]["text"],
            "",
        )


class Caption(unittest.TestCase):
    def test_uncertainty(self):
        from caption_review import decide

        coffee = [0.35, 0.2, 0.11, 0.1, 0.1]
        clock = [0.18, 0.36, 0.17, 0.1, 0.1]
        self.assertEqual(decide("午后咖啡", [coffee] * 3)["status"], "subject_match")
        self.assertEqual(decide("挂钟", [coffee] * 3)["status"], "mismatch")
        self.assertEqual(
            decide("咖啡", [coffee, coffee, clock])["status"], "review_image"
        )
        for text in ("不是咖啡", "无糖咖啡", "咖啡与挂钟", "咖啡50元", "留一刻给自己"):
            self.assertEqual(decide(text, [coffee] * 3)["status"], "review_copy")

    def test_local_run(self):
        runs = json.loads(Path("caption-results.json").read_text())
        self.assertEqual(len(runs), 2)
        for demo in runs:
            self.assertEqual(
                [x["status"] for x in demo["shots"]],
                ["subject_match", "mismatch", "review_copy"],
            )
            self.assertTrue(all(x["subject"] == demo["asset"] for x in demo["shots"]))
