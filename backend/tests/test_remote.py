import unittest
from app.security.remote import Pending

class RemoteTests(unittest.TestCase):
    def test_rules(self):
        cfg = {"remote": False, "allowed": ["app"]}
        p = Pending(load=lambda: cfg)
        with self.assertRaises(PermissionError): p.propose("open notepad")
        cfg["remote"] = True
        with self.assertRaises(ValueError): p.propose("show network details")
        key, _ = p.propose("open notepad")
        self.assertEqual(p.take(key), ("app", "notepad"))
        with self.assertRaises(ValueError): p.take(key)

    def test_revoked_before_confirm(self):
        cfg = {"remote": True, "allowed": ["app"]}
        p = Pending(load=lambda: cfg)
        key, _ = p.propose("open paint")
        cfg["allowed"] = []
        with self.assertRaises(PermissionError): p.take(key)
