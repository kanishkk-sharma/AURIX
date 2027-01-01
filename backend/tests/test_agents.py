import tempfile, unittest
from pathlib import Path
from app.agents.planner import validate
from app.agents.executor import run_plan

class AgentTests(unittest.TestCase):
    def test_validation(self):
        self.assertEqual(len(validate('[{"tool":"app","arg":"notepad"}]')), 1)
        for bad in ['[{"tool":"shell","arg":"del"}]', '[{"tool":"app","arg":"cmd"}]',
                    '[{"tool":"save_note","arg":"x"}]', "not json"]:
            with self.assertRaises(ValueError): validate(bad)

    def test_run_and_stop(self):
        steps = validate('[{"tool":"ask","arg":"poem"},{"tool":"save_note","arg":"p"}]')
        with tempfile.TemporaryDirectory() as d:
            out = run_plan(steps, None, lambda t: "text", lambda: False, lambda m: None, Path(d))
            self.assertEqual(next(Path(d).iterdir()).read_text(), "text")
            self.assertIn("Done", out)
        self.assertIn("Stopped", run_plan(steps, None, None, lambda: True, print))
