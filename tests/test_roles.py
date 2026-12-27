#!/usr/bin/env python3
"""Checks that the text kept inside the skills is the same as its source. Run: python tests/test_roles.py"""
import unittest

from sync_roles import pairs


class Roles(unittest.TestCase):
    def test_the_copies_match(self):
        for path, text in pairs():
            self.assertEqual(path.read_text(encoding="utf-8"), text, f"{path.name} changed: run tests/sync_roles.py")


if __name__ == "__main__":
    unittest.main()
