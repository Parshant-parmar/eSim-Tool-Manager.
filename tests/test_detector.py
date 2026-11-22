import sys
import os
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from detector import is_installed, get_installed_version


class TestIsInstalled(unittest.TestCase):

    def test_known_command_is_found(self):
        # python3 should exist on any machine that can run this test
        tool = {"command": "python3"}
        self.assertTrue(is_installed(tool))

    def test_unknown_command_is_not_found(self):
        tool = {"command": "definitely_not_a_real_tool_xyz"}
        self.assertFalse(is_installed(tool))


class TestGetInstalledVersion(unittest.TestCase):

    def test_missing_tool_returns_none(self):
        tool = {"command": "definitely_not_a_real_tool_xyz", "version_flag": "--version"}
        self.assertIsNone(get_installed_version(tool))

    def test_installed_tool_returns_output(self):
        tool = {"command": "python3", "version_flag": "--version"}
        version_text = get_installed_version(tool)
        self.assertIsNotNone(version_text)
        self.assertIn("Python", version_text)


if __name__ == "__main__":
    unittest.main()
