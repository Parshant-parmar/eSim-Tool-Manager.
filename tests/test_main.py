import sys
import os
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

import main


NGSPICE = {
    "name": "Ngspice",
    "command": "ngspice",
    "version_flag": "-v",
    "min_version": "34",
    "apt_package": "ngspice",
    "dependencies": []
}

KICAD = {
    "name": "KiCad",
    "command": "kicad",
    "version_flag": "--version",
    "min_version": "6.0",
    "apt_package": "kicad",
    "dependencies": []
}


class TestSplitByInstallationStatus(unittest.TestCase):

    def test_no_tools_installed(self):
        with patch("main.is_installed", return_value=False):
            installed, missing = main.split_by_installation_status([NGSPICE, KICAD])
        self.assertEqual(installed, [])
        self.assertEqual(missing, [NGSPICE, KICAD])

    def test_one_tool_installed(self):
        def fake_is_installed(tool):
            return tool is NGSPICE

        with patch("main.is_installed", side_effect=fake_is_installed):
            installed, missing = main.split_by_installation_status([NGSPICE, KICAD])

        self.assertEqual(installed, [NGSPICE])
        self.assertEqual(missing, [KICAD])

    def test_both_tools_installed(self):
        with patch("main.is_installed", return_value=True):
            installed, missing = main.split_by_installation_status([NGSPICE, KICAD])
        self.assertEqual(installed, [NGSPICE, KICAD])
        self.assertEqual(missing, [])


class TestGetSelection(unittest.TestCase):

    @patch("builtins.input", return_value="q")
    def test_quit_returns_none(self, mock_input):
        result = main.get_selection([NGSPICE, KICAD])
        self.assertIsNone(result)

    @patch("builtins.input", return_value="2")
    def test_valid_choice_returns_matching_tool(self, mock_input):
        result = main.get_selection([NGSPICE, KICAD])
        self.assertEqual(result, KICAD)

    @patch("builtins.input", side_effect=["abc", "0", "5", "1"])
    def test_invalid_input_is_rejected_then_recovers(self, mock_input):
        result = main.get_selection([NGSPICE, KICAD])
        self.assertEqual(result, NGSPICE)
        self.assertEqual(mock_input.call_count, 4)


class TestGetToolStatus(unittest.TestCase):

    @patch("main.is_installed", return_value=False)
    def test_not_installed_status(self, mock_installed):
        status = main.get_tool_status(NGSPICE)
        self.assertEqual(status, {"installed": False})

    @patch("main.is_version_compatible", return_value=(True, "meets requirement"))
    @patch("main.extract_version_number", return_value="45.2")
    @patch("main.get_installed_version", return_value="ngspice-45.2")
    @patch("main.is_installed", return_value=True)
    def test_installed_status_includes_version_info(
        self, mock_installed, mock_version_text, mock_extract, mock_compatible
    ):
        status = main.get_tool_status(NGSPICE)
        self.assertTrue(status["installed"])
        self.assertEqual(status["version_number"], "45.2")
        self.assertTrue(status["compatible"])


class TestPerformInstallation(unittest.TestCase):

    @patch("main.check_dependencies", return_value=(
        ["Automatic installation is currently supported on Linux systems using apt/apt-get.",
         "Detected OS: Windows"],
        []
    ))
    def test_unsupported_os_cancels_without_prompting(self, mock_deps):
        with patch("builtins.input") as mock_input:
            main.perform_installation(NGSPICE)
            mock_input.assert_not_called()

    @patch("main.check_dependencies", return_value=([], ["Required dependency not found: something"]))
    def test_missing_tool_dependency_cancels_without_prompting(self, mock_deps):
        with patch("builtins.input") as mock_input:
            main.perform_installation(NGSPICE)
            mock_input.assert_not_called()

    @patch("builtins.input", return_value="n")
    @patch("main.check_dependencies", return_value=([], []))
    def test_user_declines_install(self, mock_deps, mock_input):
        with patch("main.install_tool") as mock_install:
            main.perform_installation(NGSPICE)
            mock_install.assert_not_called()

    @patch("main.is_version_compatible", return_value=(True, "meets requirement"))
    @patch("main.extract_version_number", return_value="45.2")
    @patch("main.get_installed_version", return_value="ngspice-45.2")
    @patch("builtins.input", return_value="y")
    @patch("main.check_dependencies", return_value=([], []))
    @patch("main.install_tool", return_value=True)
    def test_install_success_runs_verification(
        self, mock_install, mock_deps, mock_input, mock_version_text, mock_extract, mock_compatible
    ):
        with patch("main.is_installed", return_value=True):
            main.perform_installation(NGSPICE)
        mock_install.assert_called_once_with(NGSPICE)
        mock_compatible.assert_called()

    @patch("builtins.input", return_value="y")
    @patch("main.check_dependencies", return_value=([], []))
    @patch("main.install_tool", return_value=False)
    def test_install_failure_stops_before_verification(self, mock_install, mock_deps, mock_input):
        with patch("main.is_installed") as mock_installed:
            main.perform_installation(NGSPICE)
            mock_installed.assert_not_called()


class TestShowVersionCheck(unittest.TestCase):

    @patch("main.is_installed", return_value=False)
    def test_not_installed_reports_no_and_skips_version_lookup(self, mock_installed):
        with patch("main.get_installed_version") as mock_get_version:
            main.show_version_check(NGSPICE)
            mock_get_version.assert_not_called()

    @patch("main.is_version_compatible", return_value=(True, "meets requirement"))
    @patch("main.extract_version_number", return_value="45.2")
    @patch("main.get_installed_version", return_value="ngspice-45.2")
    @patch("main.is_installed", return_value=True)
    def test_compatible_version_calls_existing_functions_and_passes(
        self, mock_installed, mock_version_text, mock_extract, mock_compatible
    ):
        main.show_version_check(NGSPICE)
        mock_installed.assert_called_once_with(NGSPICE)
        mock_version_text.assert_called_once_with(NGSPICE)
        mock_extract.assert_called_once_with("ngspice-45.2")
        mock_compatible.assert_called_once_with("ngspice-45.2", NGSPICE["min_version"])

    @patch("main.is_version_compatible", return_value=(
        False, "Installed version 10 is below the minimum required version 34."
    ))
    @patch("main.extract_version_number", return_value="10")
    @patch("main.get_installed_version", return_value="ngspice-10")
    @patch("main.is_installed", return_value=True)
    def test_incompatible_version_reports_fail(
        self, mock_installed, mock_version_text, mock_extract, mock_compatible
    ):
        # Should not raise, and should still surface the compatibility message.
        main.show_version_check(NGSPICE)
        mock_compatible.assert_called_once()


class TestToolMenu(unittest.TestCase):

    @patch("main.show_version_check")
    @patch("main.show_dependency_check")
    @patch("builtins.input", side_effect=["2", "3"])
    @patch("main.get_tool_status", return_value={
        "installed": True, "version_number": "45.2", "compatible": True, "message": "ok"
    })
    def test_installed_tool_menu_offers_check_version_and_calls_it(
        self, mock_status, mock_input, mock_dep_check, mock_version_check
    ):
        with patch("builtins.print") as mock_print:
            main.tool_menu(NGSPICE)
            printed = [str(call.args) for call in mock_print.call_args_list]
        self.assertTrue(any("Check Version" in text for text in printed))
        mock_version_check.assert_called_once_with(NGSPICE)

    @patch("main.show_version_check")
    @patch("builtins.input", side_effect=["3"])
    @patch("main.get_tool_status", return_value={
        "installed": True, "version_number": "45.2", "compatible": True, "message": "ok"
    })
    def test_installed_tool_menu_does_not_offer_install(
        self, mock_status, mock_input, mock_version_check
    ):
        with patch("builtins.print") as mock_print:
            main.tool_menu(NGSPICE)
            printed = [str(call.args) for call in mock_print.call_args_list]
        self.assertFalse(any("Install" in text and "Check Version" not in text and "eSim" not in text
                              for text in printed if "2. " in text))
        self.assertTrue(any("2. Check Version" in text for text in printed))

    @patch("main.perform_installation")
    @patch("builtins.input", side_effect=["2", "3"])
    @patch("main.get_tool_status", return_value={"installed": False})
    def test_missing_tool_menu_offers_install_not_check_version(
        self, mock_status, mock_input, mock_install
    ):
        with patch("builtins.print") as mock_print:
            main.tool_menu(NGSPICE)
            printed = [str(call.args) for call in mock_print.call_args_list]
        self.assertTrue(any("2. Install" in text for text in printed))
        self.assertFalse(any("Check Version" in text for text in printed))
        mock_install.assert_called_once_with(NGSPICE)


class TestVerifyAndReport(unittest.TestCase):

    @patch("main.is_installed", return_value=False)
    def test_executable_not_found_is_a_failure(self, mock_installed):
        with patch("main.get_installed_version") as mock_get_version:
            main.verify_and_report(NGSPICE)
            mock_get_version.assert_not_called()

    @patch("main.check_dependencies", return_value=([], []))
    @patch("main.is_version_compatible", return_value=(True, "meets requirement"))
    @patch("main.extract_version_number", return_value="45.2")
    @patch("main.get_installed_version", return_value="ngspice-45.2")
    @patch("main.is_installed", return_value=True)
    def test_full_success(self, mock_installed, mock_version_text, mock_extract, mock_compatible, mock_deps):
        main.verify_and_report(NGSPICE)
        mock_compatible.assert_called_once()
        mock_deps.assert_called_once()

    @patch("main.check_dependencies", return_value=([], []))
    @patch("main.is_version_compatible", return_value=(
        False, "Installed version 10 is below the minimum required version 34."
    ))
    @patch("main.extract_version_number", return_value="10")
    @patch("main.get_installed_version", return_value="ngspice-10")
    @patch("main.is_installed", return_value=True)
    def test_incompatible_version_is_reported_as_failure(
        self, mock_installed, mock_version_text, mock_extract, mock_compatible, mock_deps
    ):
        # should not raise, and should still reach the dependency check
        main.verify_and_report(NGSPICE)
        mock_deps.assert_called_once()


if __name__ == "__main__":
    unittest.main()
