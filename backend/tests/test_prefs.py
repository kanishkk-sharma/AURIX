import tempfile, unittest
from pathlib import Path
from app.security import prefs

class PrefsTests(unittest.TestCase):
    def test_permissions(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.json"
            self.assertTrue(prefs.allowed("app", p))
            prefs.save({**prefs.DEFAULTS, "allowed": []}, p)
            self.assertFalse(prefs.allowed("app", p))
            p.write_text("broken")
            self.assertFalse(prefs.allowed("app", p))
