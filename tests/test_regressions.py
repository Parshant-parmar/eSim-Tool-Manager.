"""Regression tests for bugs confirmed in the audit of this repository.

Style: where practical these use real subprocesses against small fake
executables placed on a temporary PATH. They do NOT run real ngspice or KiCad.
Each test names the bug it pins in its docstring.
"""
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

REPO = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(REPO, "app"))

import detector
import installer
import main
import tools
import version_checker
import dependency_checker


def make_tool(command_name="x", **overrides):
    tool = {
        "name": "Fake", "command": command_name, "version_flag": "--version",
        "min_version": "6.0", "apt_package": "fake-pkg", "dependencies": [],
    }
    tool.update(overrides)
    return tool


class FakeBinDir:
    """Temporary directory on PATH holding executable shell scripts."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = self._tmp.name
        self._patch = patch.dict(os.environ, {"PATH": self.path + os.pathsep + os.environ["PATH"]})

    def __enter__(self):
        self._patch.start()
        return self

    def __exit__(self, *exc):
        self._patch.stop()
        self._tmp.cleanup()

    def add(self, name, body):
        file_path = os.path.join(self.path, name)
        with open(file_path, "w") as handle:
            handle.write("#!/bin/sh\n" + body + "\n")
        os.chmod(file_path, os.stat(file_path).st_mode | stat.S_IEXEC)


def capture(function, *args):
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        result = function(*args)
    return result, buffer.getvalue()


# ---------------------------------------------------------------- Phase 1

class TestUnparseableVersion(unittest.TestCase):
    """Bug 1: installed tool whose version cannot be parsed must stay 'installed'."""

    def test_unparseable_output_is_still_installed(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("weirdtool", 'echo "no digits here"')
            tool = make_tool("weirdtool")
            installed, missing = main.split_by_installation_status([tool])
            status = main.get_tool_status(tool)
        self.assertEqual(installed, [tool])
        self.assertEqual(missing, [])
        self.assertTrue(status["installed"])
        self.assertIsNone(status["version_number"])
        self.assertFalse(status["compatible"])

    def test_version_probe_that_crashes_is_still_installed(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("crashtool", "exit 3")
            tool = make_tool("crashtool")
            status = main.get_tool_status(tool)
        self.assertTrue(status["installed"])
        self.assertFalse(status["compatible"])

    def test_menu_shows_installed_with_unknown_version(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("weirdtool", 'echo "nothing"')
            tool = make_tool("weirdtool")
            with patch("builtins.input", side_effect=["3"]):
                _, out = capture(main.tool_menu, tool)
        self.assertIn("Status: Installed", out)
        self.assertIn("Version: Unknown", out)
        self.assertNotIn("Not Installed", out)


class TestMalformedMinVersion(unittest.TestCase):
    """Old behaviour: int('abc') raised ValueError and crashed the menu."""

    def test_old_failure_reproduced(self):
        with self.assertRaises(ValueError):
            version_checker.version_to_tuple("abc")  # the call the old code made unguarded

    def test_is_version_compatible_does_not_raise(self):
        for bad in ("abc", "", "1..2", "6.x", None, 6):
            compatible, message = version_checker.is_version_compatible("ngspice-34", bad)
            self.assertFalse(compatible)
            self.assertIn("not a valid version", message)

    def test_valid_version_strings(self):
        for good in ("34", "6.0", "7.0.10"):
            self.assertTrue(version_checker.is_valid_version_string(good))


class TestUpdateVerificationAbsent(unittest.TestCase):
    """Bug 2 does not apply: this repository has no update command.

    The closest verifiable behaviour is that install verification requires the
    version to satisfy the minimum (covered in TestPostInstallVerification).
    """

    def test_no_update_entry_point_exists(self):
        self.assertFalse(hasattr(main, "perform_update"))
        self.assertFalse(hasattr(installer, "update_tool"))


class TestPostInstallVerification(unittest.TestCase):
    """Bug 3: after install, executable, version and dependencies are all checked."""

    def _verify(self, installed=True, text="ngspice-45.2", deps=([], [])):
        with patch("main.is_installed", return_value=installed), \
             patch("main.get_installed_version", return_value=text), \
             patch("main.check_dependencies", return_value=deps):
            return capture(main.verify_and_report, make_tool("x", min_version="34"))

    def test_success(self):
        ok, out = self._verify()
        self.assertTrue(ok)
        self.assertIn("installed successfully", out)

    def test_executable_missing_fails(self):
        ok, out = self._verify(installed=False)
        self.assertFalse(ok)
        self.assertIn("NOT FOUND", out)

    def test_version_too_low_fails(self):
        ok, out = self._verify(text="ngspice-10")
        self.assertFalse(ok)
        self.assertIn("below the minimum", out)

    def test_unparseable_version_fails(self):
        ok, out = self._verify(text="garbage")
        self.assertFalse(ok)
        self.assertIn("Version: Unknown", out)

    def test_failed_dependencies_fail(self):
        ok, out = self._verify(deps=([], ["Required dependency not found: gcc"]))
        self.assertFalse(ok)
        self.assertIn("Dependencies: FAIL", out)

    def test_perform_installation_returns_verification_result(self):
        tool = make_tool("x", min_version="34")
        with patch("main.check_dependencies", return_value=([], [])), \
             patch("builtins.input", return_value="y"), \
             patch("main.install_tool", return_value=True), \
             patch("main.verify_and_report", return_value=False):
            result, _ = capture(main.perform_installation, tool)
        self.assertFalse(result)


class TestCompatibilityInMenu(unittest.TestCase):
    """Bug 4: the interactive menu must show the Compatibility line."""

    def _menu_output(self, version_text, min_version):
        tool = make_tool("fakecmd", min_version=min_version)
        with patch("main.is_installed", return_value=True), \
             patch("main.get_installed_version", return_value=version_text), \
             patch("builtins.input", side_effect=["3"]):
            _, out = capture(main.tool_menu, tool)
        return out

    def test_pass_shown(self):
        out = self._menu_output("KiCad 7.0.10", "6.0")
        self.assertIn("Compatibility: PASS", out)

    def test_fail_shown_with_reason(self):
        out = self._menu_output("KiCad 5.1.0", "6.0")
        self.assertIn("Compatibility: FAIL", out)
        self.assertIn("below the minimum required version", out)

    def test_required_version_shown(self):
        self.assertIn("Required: >= 6.0", self._menu_output("KiCad 7.0.10", "6.0"))


# ---------------------------------------------------------------- Phase 2

class TestToolsConfigValidation(unittest.TestCase):
    """Bug 5: malformed tools.json values (the only configuration this repo has)."""

    def _load(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "tools.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(content if isinstance(content, str) else json.dumps(content))
            err = io.StringIO()
            with redirect_stderr(err):
                result = tools.load_tools(path)
        return result, err.getvalue()

    def test_shipped_tools_json_is_valid(self):
        result = tools.load_tools()
        self.assertEqual(set(result), {"ngspice", "kicad"})

    def test_missing_file(self):
        with self.assertRaises(tools.ToolConfigError):
            tools.load_tools(os.path.join(tempfile.gettempdir(), "no_such_dir_xyz", "tools.json"))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "tools.json")
            with open(path, "w") as handle:
                handle.write("{not json")
            with self.assertRaises(tools.ToolConfigError):
                tools.load_tools(path)

    def test_top_level_not_object(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "tools.json")
            with open(path, "w") as handle:
                handle.write("[1, 2]")
            with self.assertRaises(tools.ToolConfigError):
                tools.load_tools(path)

    def test_wrong_types_are_skipped_with_warning_and_good_tool_kept(self):
        good = make_tool("goodtool")
        bad_types = {"a": "string", "b": 5, "c": None, "d": make_tool("x", min_version=6),
                     "e": make_tool("x", command=["ls"]), "f": make_tool("x", dependencies="gcc"),
                     "g": make_tool("x", name="")}
        result, err = self._load({"good": good, **bad_types})
        self.assertEqual(list(result), ["good"])
        for key in bad_types:
            self.assertIn(repr(key), err)

    def test_missing_field_is_reported(self):
        entry = make_tool("x")
        del entry["version_flag"]
        result, err = self._load({"t": entry})
        self.assertEqual(result, {})
        self.assertIn("version_flag", err)

    def test_bad_min_version_rejected(self):
        result, err = self._load({"t": make_tool("x", min_version="six")})
        self.assertEqual(result, {})
        self.assertIn("min_version", err)

    def test_path_like_command_rejected(self):
        for command in ("/bin/sh", "../evil", "a b", "-x", ""):
            result, _ = self._load({"t": make_tool(command)})
            self.assertEqual(result, {}, command)

    def test_main_reports_config_error_without_traceback(self):
        with patch("main.load_tools", side_effect=tools.ToolConfigError("boom")):
            err = io.StringIO()
            with redirect_stderr(err):
                code = main.main()
        self.assertEqual(code, 1)
        self.assertIn("boom", err.getvalue())

    def test_main_with_no_valid_tools_exits_nonzero(self):
        with patch("main.load_tools", return_value={}):
            code, _ = capture(main.main)
        self.assertEqual(code, 1)


class TestNoWritableState(unittest.TestCase):
    """Bugs 6, 7, 9, 15 describe config/log writes, a logs command and an update
    command. None exist here; this pins that the application writes no files."""

    def test_no_file_writing_in_source(self):
        import re
        for name in os.listdir(os.path.join(REPO, "app")):
            if name.endswith(".py"):
                with open(os.path.join(REPO, "app", name)) as handle:
                    text = handle.read()
                self.assertIsNone(re.search(r"open\([^)]*['\"][wax+]", text), name)
                self.assertNotIn("write_text", text, name)

    def test_no_logs_or_update_commands(self):
        for name in ("logs", "update"):
            self.assertFalse(hasattr(main, name))


class TestBrokenPipeAndEof(unittest.TestCase):
    """Bug 8 (BrokenPipeError) and closed-stdin handling."""

    def test_run_swallows_broken_pipe(self):
        with patch("main.main", side_effect=BrokenPipeError), \
             patch("main.os.dup2"), patch("main.os.open", return_value=99):
            self.assertEqual(main.run(), 0)

    def test_run_handles_eof(self):
        with patch("main.main", side_effect=EOFError):
            err = io.StringIO()
            with redirect_stderr(err):
                code = main.run()
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", err.getvalue())

    def test_run_handles_ctrl_c(self):
        with patch("main.main", side_effect=KeyboardInterrupt), redirect_stderr(io.StringIO()):
            self.assertEqual(main.run(), 130)

    def _spawn(self):
        return subprocess.Popen(
            [sys.executable, os.path.join(REPO, "app", "main.py")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def test_real_process_closed_stdout_pipe(self):
        process = self._spawn()
        process.stdout.readline()
        process.stdout.close()           # like `| head -1`
        try:
            process.stdin.write("1\n" * 50)
            process.stdin.close()
        except BrokenPipeError:
            pass
        stderr = process.stderr.read()
        process.wait(timeout=30)
        self.assertNotIn("Traceback", stderr)
        self.assertNotIn("BrokenPipeError", stderr)

    def test_real_process_stdin_closed(self):
        completed = subprocess.run(
            [sys.executable, os.path.join(REPO, "app", "main.py")],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
        self.assertEqual(completed.returncode, 1)
        self.assertNotIn("Traceback", completed.stderr)


class TestTerminalInjection(unittest.TestCase):
    """Bug 10 (log injection). No logging exists; the equivalent sink is the
    terminal, where tool fields from tools.json are printed. Control characters
    (ANSI escapes, newlines) are rejected at load time."""

    def test_escape_and_newline_in_fields_rejected(self):
        for field in ("name", "command", "version_flag", "apt_package", "min_version"):
            for payload in ("x\x1b[2J", "x\nFake line", "x\r", "x\x00"):
                problems = tools.validate_tool("t", make_tool("ok", **{field: payload}))
                self.assertTrue(problems, (field, payload))

    def test_user_typed_input_is_never_echoed(self):
        with patch("builtins.input", side_effect=["\x1b[31mevil", "q"]):
            _, out = capture(main.get_selection, [make_tool("a")])
        self.assertNotIn("evil", out)


class TestPrerequisitesForInstalledTools(unittest.TestCase):
    """Bug 11: an already-installed tool must not look broken because the
    platform cannot *install* packages."""

    def test_installed_tool_on_unsupported_os_gets_explanatory_note(self):
        tool = make_tool("python3")
        with patch("dependency_checker.platform.system", return_value="Darwin"):
            _, out = capture(main.show_dependency_check, tool)
        self.assertIn("already installed", out)

    def test_missing_tool_on_unsupported_os_gets_no_such_note(self):
        tool = make_tool("definitely_not_a_real_tool_xyz")
        with patch("dependency_checker.platform.system", return_value="Darwin"):
            _, out = capture(main.show_dependency_check, tool)
        self.assertNotIn("already installed", out)
        self.assertIn("Detected OS: Darwin", out)

    def test_installed_tool_menu_never_offers_install(self):
        tool = make_tool("python3")
        with patch("builtins.input", side_effect=["3"]):
            _, out = capture(main.tool_menu, tool)
        self.assertNotIn("2. Install", out)
        self.assertIn("2. Check Version", out)


# ---------------------------------------------------------------- Phase 3

class TestVersionSelection(unittest.TestCase):
    """Bug 12: never blindly take the first dotted number of stdout+stderr."""

    def test_old_failure_reproduced(self):
        combined = "libfoo 2.4.1 loaded\nKiCad 7.0.10\n"
        self.assertEqual(version_checker.extract_version_number(combined), "2.4.1")

    def test_noise_line_before_real_version_on_stdout(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("kicad", 'echo "libfoo 2.4.1 loaded"; echo "KiCad 7.0.10"')
            tool = make_tool("kicad", name="KiCad")
            text = detector.get_installed_version(tool)
        self.assertEqual(version_checker.extract_version_number(text), "7.0.10")

    def test_stderr_noise_ignored_when_stdout_has_version(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("kicad", 'echo "Gtk-WARNING: theme 3.24.1" >&2; echo "7.0.10"')
            text = detector.get_installed_version(make_tool("kicad", name="KiCad"))
        self.assertEqual(version_checker.extract_version_number(text), "7.0.10")

    def test_stderr_used_when_stdout_empty(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("kicad", 'echo "KiCad 8.0.1" >&2')
            text = detector.get_installed_version(make_tool("kicad", name="KiCad"))
        self.assertEqual(version_checker.extract_version_number(text), "8.0.1")

    def test_stderr_line_naming_tool_preferred_over_stderr_noise(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("kicad", 'echo "warn 3.24.1" >&2; echo "kicad 7.0.2" >&2')
            text = detector.get_installed_version(make_tool("kicad", name="KiCad"))
        self.assertEqual(version_checker.extract_version_number(text), "7.0.2")

    def test_no_version_anywhere_returns_text_without_crashing(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("kicad", 'echo "hello"')
            text = detector.get_installed_version(make_tool("kicad", name="KiCad"))
        self.assertIsNone(version_checker.extract_version_number(text))


class TestPackageNameValidation(unittest.TestCase):
    """Bug 13: apt package names must not be able to inject options."""

    BAD = ["-oAPT::Update::Pre-Invoke::=touch /tmp/x", "--purge", "-y", "pkg=1.0",
           "../x.deb", "/tmp/x.deb", "pkg name", "pkg;rm", "", "UPPER", "a\nb"]

    def test_bad_names_never_reach_subprocess(self):
        for name in self.BAD:
            with patch("installer.platform.system", return_value="Linux"), \
                 patch("installer.subprocess.run") as run:
                result, out = capture(installer.install_tool, {"name": "T", "apt_package": name})
            self.assertFalse(result, name)
            run.assert_not_called()
            self.assertIn("not a valid package name", out)

    def test_good_names_accepted(self):
        for name in ("ngspice", "kicad", "libngspice0-dev", "g++", "python3.12"):
            self.assertTrue(tools.is_valid_package_name(name), name)

    def test_non_string_rejected(self):
        for value in (None, 5, ["a"]):
            self.assertFalse(tools.is_valid_package_name(value))


class TestRootAndEnvironment(unittest.TestCase):
    """Bug 14: sudo only when needed; version probe environment."""

    def _command(self, root):
        with patch("installer.platform.system", return_value="Linux"), \
             patch("installer.running_as_root", return_value=root), \
             patch("installer.subprocess.run") as run:
            run.return_value.returncode = 0
            capture(installer.install_tool, {"name": "T", "apt_package": "ngspice"})
        return run.call_args[0][0]

    def test_root_does_not_use_sudo(self):
        self.assertEqual(self._command(True), ["apt-get", "install", "-y", "ngspice"])

    def test_non_root_uses_sudo(self):
        self.assertEqual(self._command(False)[0], "sudo")

    def test_root_does_not_require_sudo_binary(self):
        def which(command):
            return "/usr/bin/apt-get" if command == "apt-get" else None
        with patch("dependency_checker.platform.system", return_value="Linux"), \
             patch("dependency_checker.running_as_root", return_value=True), \
             patch("dependency_checker.shutil.which", side_effect=which):
            system_issues, _ = dependency_checker.check_dependencies({"dependencies": []})
        self.assertEqual(system_issues, [])

    def test_non_root_without_sudo_is_reported(self):
        def which(command):
            return "/usr/bin/apt-get" if command == "apt-get" else None
        with patch("dependency_checker.platform.system", return_value="Linux"), \
             patch("dependency_checker.running_as_root", return_value=False), \
             patch("dependency_checker.shutil.which", side_effect=which):
            system_issues, _ = dependency_checker.check_dependencies({"dependencies": []})
        self.assertEqual(len(system_issues), 1)

    def test_version_probe_uses_c_locale(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("localetool", 'echo "tool 1.$LC_ALL"')
            with patch.dict(os.environ, {"LC_ALL": "de_DE.UTF-8"}):
                text = detector.get_installed_version(make_tool("localetool"))
        self.assertEqual(text, "tool 1.C")

    def test_version_probe_cannot_wait_on_stdin(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("stdintool", 'cat >/dev/null; echo "tool 2.0"')
            text = detector.get_installed_version(make_tool("stdintool"))
        self.assertEqual(text, "tool 2.0")

    def test_install_ctrl_c_returns_false(self):
        with patch("installer.platform.system", return_value="Linux"), \
             patch("installer.subprocess.run", side_effect=KeyboardInterrupt):
            result, _ = capture(installer.install_tool, {"name": "T", "apt_package": "ngspice"})
        self.assertFalse(result)


class TestPackageManagerSafety(unittest.TestCase):
    """Bug 16: only `apt-get install` is ever issued: never upgrade,
    dist-upgrade or a pacman -Sy style partial refresh."""

    def test_only_install_subcommand_is_used(self):
        with patch("installer.platform.system", return_value="Linux"), \
             patch("installer.subprocess.run") as run:
            run.return_value.returncode = 0
            capture(installer.install_tool, {"name": "T", "apt_package": "ngspice"})
        command = run.call_args[0][0]
        self.assertIn("install", command)
        for forbidden in ("upgrade", "dist-upgrade", "full-upgrade", "-Sy", "-Syu", "pacman"):
            self.assertNotIn(forbidden, command)


class TestTimeoutAndRepeatedChecks(unittest.TestCase):
    """Bug 17: hung probes are bounded; the menu does not re-run the tool each loop."""

    def test_hanging_probe_times_out_and_tool_stays_installed(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("slowtool", "sleep 30")
            tool = make_tool("slowtool")
            with patch.object(detector, "VERSION_TIMEOUT_SECONDS", 0.5):
                import time
                start = time.monotonic()
                text = detector.get_installed_version(tool)
                elapsed = time.monotonic() - start
            self.assertTrue(detector.is_installed(tool))
        self.assertIsNone(text)
        self.assertLess(elapsed, 10)

    def test_menu_computes_status_once_across_many_choices(self):
        status = {"installed": True, "version_number": "1.0", "compatible": True, "message": "ok"}
        with patch("main.get_tool_status", return_value=status) as get_status, \
             patch("main.show_dependency_check"), patch("main.show_version_check"), \
             patch("builtins.input", side_effect=["1", "2", "9", "1", "3"]):
            capture(main.tool_menu, make_tool("x"))
        self.assertEqual(get_status.call_count, 1)

    def test_menu_refreshes_status_after_install(self):
        statuses = [{"installed": False}, {"installed": True, "version_number": "1.0",
                                           "compatible": True, "message": "ok"}]
        with patch("main.get_tool_status", side_effect=statuses) as get_status, \
             patch("main.perform_installation"), \
             patch("builtins.input", side_effect=["2", "3"]):
            _, out = capture(main.tool_menu, make_tool("x"))
        self.assertEqual(get_status.call_count, 2)
        self.assertIn("Status: Installed", out)


if __name__ == "__main__":
    unittest.main()


class TestMainLoop(unittest.TestCase):
    """End-to-end through main(): real detection of fake executables."""

    def test_select_installed_tool_then_back_then_quit(self):
        with FakeBinDir() as bin_dir:
            bin_dir.add("faketool", 'echo "faketool 9.1"')
            registry = {"fake": make_tool("faketool", name="FakeTool", min_version="6.0"),
                        "gone": make_tool("definitely_not_a_real_tool_xyz", name="Gone")}
            with patch("main.load_tools", return_value=registry), \
                 patch("builtins.input", side_effect=["1", "3", "q"]):
                code, out = capture(main.main)
        self.assertEqual(code, 0)
        self.assertIn("1. FakeTool", out)
        self.assertIn("2. Gone", out)
        self.assertIn("Version: 9.1", out)
        self.assertIn("Compatibility: PASS", out)
        self.assertIn("Goodbye", out)

    def test_select_missing_tool_menu_offers_install(self):
        registry = {"gone": make_tool("definitely_not_a_real_tool_xyz", name="Gone")}
        with patch("main.load_tools", return_value=registry), \
             patch("builtins.input", side_effect=["1", "3", "q"]):
            _, out = capture(main.main)
        self.assertIn("Status: Not Installed", out)
        self.assertIn("2. Install", out)
