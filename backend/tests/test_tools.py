import unittest
from app.tools.router import parse

class RouterTests(unittest.TestCase):
    def test_commands(self):
        self.assertEqual(parse("Can you please open Notepad?"), ("app", "notepad"))
        self.assertEqual(parse("Volume up."), ("volume", "up"))
        self.assertEqual(parse("Take a screenshot"), ("screenshot", ""))

    def test_not_commands(self):
        for text in ["How do I open Notepad?", "open cmd", "delete file x",
                     "create folder ..\\..\\Windows", "open notepad and delete everything"]:
            self.assertIsNone(parse(text), text)
