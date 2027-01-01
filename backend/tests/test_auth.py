import unittest
from app.security.auth import token_ok

class AuthTests(unittest.TestCase):
    def test_token(self):
        good = "x" * 40
        self.assertTrue(token_ok(f"Bearer {good}", good))
        self.assertFalse(token_ok("Bearer nope", good))
        self.assertFalse(token_ok("Bearer ", ""))
        self.assertFalse(token_ok("Bearer abc", "abc"))
