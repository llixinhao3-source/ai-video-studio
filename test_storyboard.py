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
