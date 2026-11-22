import sys
import os
import unittest
import subprocess
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from installer import install_tool


TEST_TOOL = {"name": "Ngspice", "apt_package": "ngspice"}


class TestInstallTool(unittest.TestCase):

    @patch("installer.platform.system", return_value="Windows")
    def test_unsupported_os_returns_false(self, mock_system):
        result = install_tool(TEST_TOOL)
        self.assertFalse(result)

    @patch("installer.running_as_root", return_value=False)  # pin uid: expected command includes sudo
    @patch("installer.subprocess.run")
    @patch("installer.platform.system", return_value="Linux")
    def test_successful_install_returns_true(self, mock_system, mock_run, mock_root):
        mock_run.return_value = MagicMock(returncode=0)

        result = install_tool(TEST_TOOL)

        self.assertTrue(result)
        called_command = mock_run.call_args[0][0]
        self.assertEqual(called_command, ["sudo", "apt-get", "install", "-y", "ngspice"])

    @patch("installer.subprocess.run")
    @patch("installer.platform.system", return_value="Linux")
    def test_failed_install_returns_false(self, mock_system, mock_run):
        mock_run.return_value = MagicMock(returncode=1)

        result = install_tool(TEST_TOOL)

        self.assertFalse(result)

    @patch("installer.subprocess.run", side_effect=subprocess.SubprocessError("boom"))
    @patch("installer.platform.system", return_value="Linux")
    def test_subprocess_exception_returns_false(self, mock_system, mock_run):
        result = install_tool(TEST_TOOL)
        self.assertFalse(result)

    @patch("installer.subprocess.run")
    @patch("installer.platform.system", return_value="Linux")
    def test_does_not_use_shell_true(self, mock_system, mock_run):
        mock_run.return_value = MagicMock(returncode=0)

        install_tool(TEST_TOOL)

        # shell=True should never be passed
        self.assertNotIn("shell", mock_run.call_args[1])


if __name__ == "__main__":
    unittest.main()
