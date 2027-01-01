import unittest
from director import direct


class DirectorTests(unittest.TestCase):
    def test_conflict(self):
        for text in ("火箭", "不是咖啡", "猫和咖啡", ""):
            out = direct(
                [dict(label="coffee", end=2000)], [(100, text)], lambda *_: self.fail()
            )
            self.assertEqual(out["shots"][0]["text"], "")

    def test_claim(self):
        shot = direct(
            [dict(label="rocket", end=2000)], [(140, "这是火箭")], lambda *_: "火箭升空"
        )["shots"][0]
        self.assertEqual(shot["text"], "这是火箭")
        self.assertEqual(shot["status"], "transcript")

    def test_match(self):
        shots = [
            dict(label="coffee", end=1000, matches=[(0.96, "a"), (0.94, "b")]),
            dict(label="cat", end=2000, matches=[(0.96, "c")]),
        ]
        out = direct(
            shots, [(300, "咖啡"), (1000, "小猫")], lambda sub, _: "一起看看" + sub
        )["shots"]
        self.assertNotIn("asset", out[0])
        self.assertEqual(out[1]["asset"], "c")
        self.assertEqual(out[1]["text"], "一起看看猫")
