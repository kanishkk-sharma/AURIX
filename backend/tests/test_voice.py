import unittest
from app.voice.speech_utils import Endpointer, clean_for_speech, pick_voice

class VoiceTests(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(clean_for_speech("**Hi** [docs](http://x.y)"), "Hi docs")

    def test_voice(self):
        self.assertEqual(pick_voice("hello", "en"), "en")
        self.assertEqual(pick_voice("नमस्ते", "en"), "hi-IN-SwaraNeural")

    def test_endpoint(self):
        e = Endpointer(silence_blocks=3)
        states = [e.feed(x) for x in [0.001] * 10 + [0.2] * 5 + [0.001] * 3]
        self.assertEqual(states[-1], "done")
        self.assertEqual(states.count("done"), 1)

    def test_silence_never_starts(self):
        e = Endpointer()
        self.assertEqual({e.feed(0.001) for _ in range(100)}, {"wait"})
