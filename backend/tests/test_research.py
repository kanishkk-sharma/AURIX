import asyncio, tempfile, unittest
from pathlib import Path
from app.research.service import parse, run

class Fake:
    async def research(self, system, prompt):
        return "Finding.", {"https://example.com": "Example"}

class ResearchTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse("Research solar panels.")[0], "research")
        self.assertIsNone(parse("How do I research a topic?"))

    def test_sources_and_report(self):
        self.assertIn("https://example.com", asyncio.run(run(Fake(), "research", "x")))
        with tempfile.TemporaryDirectory() as d:
            asyncio.run(run(Fake(), "report", "x", Path(d)))
            self.assertEqual(len(list(Path(d).iterdir())), 1)
