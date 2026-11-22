"""Regression tests for bugs found during real-world validation on Ubuntu 24.04.

Bug RW-1: `kicad --version` is the GUI binary. Headless, it prints
"HH:MM:SS: Error: Unable to initialize GTK+..." to stderr and exits 255; the
integer fallback parser read the clock's hour as the version ("06").

The fake-script tests always run. The TestRealBinaries tests run only when the
real executables are installed and are SKIPPED otherwise.
"""
import os
import shutil
import sys
import unittest
import unittest.mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
sys.path.insert(0, os.path.dirname(__file__))

import detector
import main
import tools
import version_checker
from test_regressions import FakeBinDir, make_tool

GTK_ERROR = '''echo "06:31:31: Error: Unable to initialize GTK+, is DISPLAY set properly?" >&2; exit 255'''


def kicad_tool(**overrides):
    options = {"name": "KiCad", "min_version": "6.0", "version_command": "kicad-cli"}
    options.update(overrides)
    return make_tool("kicad", **options)


class TestHeadlessKicad(unittest.TestCase):

    def test_failing_gui_probe_is_not_parsed_as_version(self):
        with FakeBinDir() as b:
            b.add("kicad", GTK_ERROR)
            text = detector.get_installed_version(make_tool("kicad", name="KiCad"))
        self.assertIsNone(version_checker.extract_version_number(text))

    def test_version_comes_from_kicad_cli_when_gui_probe_fails(self):
        with FakeBinDir() as b:
            b.add("kicad", GTK_ERROR)
            b.add("kicad-cli", 'echo "7.0.11"')
            text = detector.get_installed_version(kicad_tool())
        self.assertEqual(version_checker.extract_version_number(text), "7.0.11")

    def test_status_reports_true_version_and_compat(self):
        with FakeBinDir() as b:
            b.add("kicad", GTK_ERROR)
            b.add("kicad-cli", 'echo "7.0.11"')
            status = main.get_tool_status(kicad_tool(min_version="7.0"))
        self.assertTrue(status["installed"])
        self.assertEqual(status["version_number"], "7.0.11")
        self.assertTrue(status["compatible"])

    def test_old_kicad_without_cli_falls_back_to_main_binary(self):
        with FakeBinDir() as b:
            b.add("kicad", 'echo "6.0.11"')
            # no kicad-cli on purpose (KiCad 6 does not ship it)
            real_which = shutil.which
            with unittest.mock.patch("detector.shutil.which",
                                     side_effect=lambda c: None if c == "kicad-cli" else real_which(c)):
                text = detector.get_installed_version(kicad_tool())
        self.assertEqual(version_checker.extract_version_number(text), "6.0.11")

    def test_nothing_usable_gives_unknown_not_a_guess(self):
        with FakeBinDir() as b:
            b.add("kicad", GTK_ERROR)
            status = main.get_tool_status(make_tool("kicad", name="KiCad"))
        self.assertTrue(status["installed"])
        self.assertIsNone(status["version_number"])
        self.assertFalse(status["compatible"])

    def test_headless_false_pass_and_false_fail_both_gone(self):
        """Old code: GTK error -> '06' -> PASS for min 6.0 and FAIL for min 7.0."""
        with FakeBinDir() as b:
            b.add("kicad", GTK_ERROR)
            for minimum in ("6.0", "7.0"):
                status = main.get_tool_status(make_tool("kicad", name="KiCad", min_version=minimum))
                self.assertIsNone(status["version_number"], minimum)
                self.assertFalse(status["compatible"], minimum)


class TestVersionCommandNoiseSelection(unittest.TestCase):
    def test_noise_line_from_kicad_cli_does_not_win_over_tool_line(self):
        with FakeBinDir() as b:
            b.add("kicad", "exit 1")
            b.add("kicad-cli", 'echo "libfoo 2.4.1 loaded"; echo "KiCad 7.0.11"')
            text = detector.get_installed_version(kicad_tool())
        self.assertEqual(version_checker.extract_version_number(text), "7.0.11")


class TestVersionCommandConfig(unittest.TestCase):

    def test_shipped_kicad_uses_kicad_cli(self):
        self.assertEqual(tools.load_tools()["kicad"].get("version_command"), "kicad-cli")

    def test_version_command_must_be_plain_name(self):
        for bad in ("/usr/bin/kicad-cli", "-x", "a b", 5, ["kicad-cli"], ""):
            self.assertTrue(tools.validate_tool("t", make_tool("x", version_command=bad)), bad)

    def test_version_command_optional(self):
        self.assertEqual(tools.validate_tool("t", make_tool("x")), [])
        self.assertEqual(tools.validate_tool("t", make_tool("x", version_command="kicad-cli")), [])


@unittest.skipUnless(shutil.which("ngspice"), "real ngspice not installed")
class TestRealNgspice(unittest.TestCase):
    def test_detects_real_version(self):
        tool = tools.load_tools()["ngspice"]
        status = main.get_tool_status(tool)
        self.assertTrue(status["installed"])
        self.assertRegex(status["version_number"], r"^\d+(\.\d+)*$")
        self.assertTrue(status["compatible"])


@unittest.skipUnless(shutil.which("kicad") and shutil.which("kicad-cli"), "real KiCad not installed")
class TestRealKicad(unittest.TestCase):
    def test_detected_version_matches_kicad_cli(self):
        import subprocess
        expected = subprocess.run(["kicad-cli", "--version"], capture_output=True, text=True,
                                  stdin=subprocess.DEVNULL).stdout.strip()
        status = main.get_tool_status(tools.load_tools()["kicad"])
        self.assertTrue(status["installed"])
        self.assertEqual(status["version_number"], version_checker.extract_version_number(expected))
        self.assertTrue(status["compatible"])


if __name__ == "__main__":
    unittest.main()


class TestUnencodableTerminal(unittest.TestCase):
    """Bug RW-2: with a stdout encoding that cannot represent the check/cross
    characters (e.g. PYTHONIOENCODING=ascii, legacy locales) printing an
    installed tool crashed with UnicodeEncodeError."""

    APP = os.path.join(os.path.dirname(__file__), "..", "app")

    def _run(self, code, encoding):
        import subprocess
        env = dict(os.environ, PYTHONIOENCODING=encoding)
        return subprocess.run([sys.executable, "-c", code], cwd=self.APP, env=env,
                              capture_output=True, text=True, timeout=30)

    def test_marks_fall_back_to_ascii(self):
        done = self._run("import main; print(main.MARK_PASS, main.MARK_FAIL)", "ascii")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_marks_stay_unicode_on_utf8(self):
        done = self._run("import main; print(main.MARK_PASS, main.MARK_FAIL)", "utf-8")
        self.assertEqual(done.stdout.strip(), "\u2713 \u2717")

    def test_installed_tool_screen_prints_on_ascii_terminal(self):
        code = ("import main\n"
                "main.print_startup_screen([{'name': 'Ngspice'}], [])\n"
                "main.print_tool_status({'name': 'Ngspice', 'min_version': '34'}, "
                "{'installed': True, 'version_number': '42', 'compatible': True, 'message': ''})")
        done = self._run(code, "ascii")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("Compatibility: PASS", done.stdout)
