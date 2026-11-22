import sys
import os
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from dependency_checker import check_dependencies


class TestCheckDependencies(unittest.TestCase):

    @patch("dependency_checker.platform.system", return_value="Linux")
    @patch("dependency_checker.shutil.which")
    def test_all_prerequisites_present_gives_no_issues(self, mock_which, mock_system):
        # apt-get, sudo, and any tool dependency are all "found"
        mock_which.return_value = "/usr/bin/fake"
        tool = {"dependencies": []}

        system_issues, tool_issues = check_dependencies(tool)

        self.assertEqual(system_issues, [])
        self.assertEqual(tool_issues, [])

    @patch("dependency_checker.platform.system", return_value="Windows")
    def test_non_linux_reports_system_issue(self, mock_system):
        tool = {"dependencies": []}

        system_issues, tool_issues = check_dependencies(tool)

        self.assertEqual(len(system_issues), 2)
        self.assertIn("Windows", system_issues[1])
        self.assertEqual(tool_issues, [])

    @patch("dependency_checker.running_as_root", return_value=False)  # pin uid: sudo is only required for non-root
    @patch("dependency_checker.platform.system", return_value="Linux")
    @patch("dependency_checker.shutil.which", return_value=None)
    def test_missing_apt_get_and_sudo_are_system_issues(self, mock_which, mock_system, mock_root):
        tool = {"dependencies": []}

        system_issues, tool_issues = check_dependencies(tool)

        self.assertEqual(len(system_issues), 2)
        self.assertEqual(tool_issues, [])

    @patch("dependency_checker.platform.system", return_value="Linux")
    def test_missing_tool_dependency_is_a_tool_issue(self, mock_system):
        def fake_which(command):
            if command in ("apt-get", "sudo"):
                return "/usr/bin/" + command
            return None

        with patch("dependency_checker.shutil.which", side_effect=fake_which):
            tool = {"dependencies": ["definitely_not_a_real_dependency_xyz"]}
            system_issues, tool_issues = check_dependencies(tool)

        self.assertEqual(system_issues, [])
        self.assertEqual(len(tool_issues), 1)


if __name__ == "__main__":
    unittest.main()
