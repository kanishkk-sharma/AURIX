import unittest
from app.voice.wake import WakeDetector

class Fake:
    def __init__(self, scores): self.scores = iter(scores)
    def predict(self, frame): return {"x": next(self.scores)}
    def reset(self): pass

class WakeTests(unittest.TestCase):
    def test_needs_consecutive_hits(self):
        d = WakeDetector(Fake([0.9, 0.1, 0.9, 0.9]))
        self.assertEqual([d.feed(None) for _ in range(4)], [False, False, False, True])
        d.reset()
        self.assertEqual(d.hits, 0)
