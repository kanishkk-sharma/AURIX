import unittest
from app.memory.store import MemoryStore

class MemoryTests(unittest.TestCase):
    def test_commands(self):
        s = MemoryStore(":memory:")
        self.assertEqual(s.command("Remember that I like green tea."), "Saved as memory 1.")
        self.assertIn("green tea", s.context("which tea?", "new"))
        self.assertEqual(s.command("edit memory 1 to I like coffee"), "Updated.")
        self.assertEqual(s.command("forget memory 1"), "Deleted.")
        self.assertIsNone(s.command("Do you remember me?"))

    def test_history(self):
        s = MemoryStore(":memory:")
        s.log("a", "user", "my project is AURIX")
        self.assertIn("AURIX", s.context("project status", "b"))
        s.command("clear history")
        self.assertTrue(s.history())
        s.command("confirm clear history")
        self.assertEqual(s.history(), [])
