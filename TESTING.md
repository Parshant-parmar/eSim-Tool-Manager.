# Testing

## Running

```bash
python3 -m unittest discover -s tests
python3 -m pytest --cov=app --cov-branch      # needs pytest, pytest-cov
```

Last full run (Ubuntu 24.04.5, KiCad 7.0.11 and Ngspice 42 installed): **123 passed, 0 failed, 0 skipped** on Python 3.12.3 as root, on 3.12.3 as an unprivileged user, and on Python 3.8.20. Line+branch coverage of `app/`: **96%** (`main.py` 94%, `tools.py` 97%, `dependency_checker.py` 97%, others 100%). `tests/test_real_world.py` contains tests that are skipped when the real `ngspice`, `kicad` or `kicad-cli` are not installed, so a machine without them reports a few skips.

## Final stabilization run (reproducible)

The paragraph above is the earlier validation record and is kept unchanged. A later independent audit reported 120 passed / 1 failed / 2 skipped. That was reproduced exactly on the pre-fix source, then fixed in `app/main.py` (`run()`), and re-verified.

**Why it was missed earlier:** `test_real_process_closed_stdout_pipe` only fails when the child's stdout is *buffered*. If the environment sets `PYTHONUNBUFFERED=1` (as the validation sandbox did), every write fails immediately and the old handler works. To reproduce, run with the variable unset:

```bash
env -u PYTHONUNBUFFERED python3 -m unittest tests.test_regressions.TestBrokenPipeAndEof
```

Before the fix, with buffering enabled (Python 3.12.3 and 3.8.20): `AssertionError: 'BrokenPipeError' unexpectedly found in "\nInput closed. Exiting.\nException ignored in: <_io.TextIOWrapper name='<stdout>' ...>\nBrokenPipeError: [Errno 32] Broken pipe"`, exit status 120. After the fix: stderr is only `Input closed. Exiting.`, exit status 1.

Final results (Ubuntu 24.04.5, stdout buffering enabled, `-B`, no caches kept):

| Run | Result |
|---|---|
| Pre-fix source, Python 3.12.3, ngspice/KiCad absent | 120 passed, **1 failed** (the BrokenPipe test), 2 skipped |
| Fixed source, Python 3.12.3 as root, `python3 -m unittest discover -s tests` | 123 run, OK, 0 failed, 0 skipped |
| Fixed source, Python 3.12.3 as root, `python3 -m pytest -q --cov=app --cov-branch` | **123 passed**, coverage **96%** (`main.py` 93%, `tools.py` 97%, `dependency_checker.py` 97%, others 100%) |
| Fixed source, Python 3.12.3 as unprivileged user | 123 run, OK |
| Fixed source, Python 3.8.20 | 123 run, OK |
| Fixed source, Python 3.12.3, ngspice/KiCad absent | 121 passed, 0 failed, **2 skipped** |

The 2 skips in the last row are `TestRealNgspice` and `TestRealKicad` ("real ngspice not installed", "real KiCad not installed"). They are environment-dependent and run automatically when the tools exist; in the 0-skip rows Ngspice 42 and KiCad 7.0.11 had been installed with `apt-get` directly. This run did **not** repeat a real install *through the app*; the real-install evidence remains the manual run in VALIDATION_REPORT.md. The `main.py` coverage dropped from 94% to 93% only because the new guarded-flush lines (the `BrokenPipeError` branch inside `_flush_stdout` and the Ctrl-C flush) are not exercised by a dedicated test.

Test kinds in the suite: unit tests with mocks (installer/`apt-get`, `platform`, `shutil.which`, `input`); real-subprocess tests (fake scripts on a temporary `PATH`, and `python app/main.py` spawned as a real process for EOF and closed-pipe cases); and real-binary tests against installed Ngspice/KiCad.

## Original test preservation

The uploaded repository contained **48 tests** in five files and no git history. All 48 are still present, none were deleted, and no assertion was weakened or removed.

**Two** of them were edited, only by adding a `@patch(...running_as_root, return_value=False)` decorator and the matching parameter:

| Test | Why |
|---|---|
| `test_installer.py::test_successful_install_returns_true` | Asserts the command is `["sudo", "apt-get", ...]`. The code now omits `sudo` for root, so the test pins a non-root user to stay deterministic. |
| `test_dependency_checker.py::test_missing_apt_get_and_sudo_are_system_issues` | Asserts 2 system issues (apt-get and sudo). Root no longer needs `sudo`, so the test pins a non-root user. |

Verified: the untouched original 48 tests pass 48/48 against the new code as a non-root user; as root exactly those two fail, which is the intended behaviour change.

**About "40 modified original tests":** that figure does not match this repository (48 originals, 2 modified), and I have no earlier version of the test suite to compare against. It is therefore not reproduced in these docs. If the claim refers to a different branch or an earlier revision, that history needs to be supplied to document it.

## New regression tests

**60 new tests** in `tests/test_regressions.py` and **15 more** in `tests/test_real_world.py` (bugs found during real-world validation), grouped by the bug number they cover (see table below). Several include an "old failure reproduced" check; the others were reproduced by hand against the original source (see "Old failures reproduced").

## Mocked vs. real

Real (no mocking of the unit under test):
- Version probing runs real subprocesses against small fake shell scripts on a temporary `PATH` (noise lines, stderr-only output, hang/timeout, stdin reads, `LC_ALL`, crash exit codes).
- `tools.json` loading uses real temporary files.
- The BrokenPipe and closed-stdin tests spawn `python app/main.py` as a real process.
- `main()` loop tests use real detection of fake executables.
- `TestRealNgspice` / `TestRealKicad` run against the real installed tools (skipped if absent).

Mocked:
- `subprocess.run` for `apt-get` in all installer tests. **No real package was installed by any test.**
- `platform.system`, `shutil.which` (dependency checker), `os.geteuid` wrapper (`running_as_root`), `input`.
- Most original `test_main.py` tests mock detection and version helpers.

Not covered by the automated suite: a real `apt-get install` (done by hand, see VALIDATION_REPORT.md), non-Linux hosts, KiCad/Ngspice releases other than 7.0.11 / 42.

## Audit item mapping

| # | Item | Result |
|---|---|---|
| 1 | Unparseable version reported as uninstalled | Not reproducible in this code (installed = executable on PATH). Pinned by regression tests. Related real crash fixed: malformed `min_version` raised `ValueError`. |
| 2 | Update verification | Not applicable: no update command exists. Install verification already requires the version to meet the minimum. |
| 3 | Post-install verification | Present; made `verify_and_report` / `perform_installation` return a success result; failure modes tested. |
| 4 | Compatibility in menu | Was displayed; now also shows the failure reason. Tested through `tool_menu`. |
| 5 | Malformed configuration | Fixed (validation). `version_regex` does not exist here. |
| 6 | Unwritable config/log dirs | Not applicable: program writes nothing. Pinned by a test. |
| 7 | `logs -n` | Not applicable: no `logs` command. |
| 8 | BrokenPipeError | Fixed, plus EOF and Ctrl-C. |
| 9 | Update exit codes | Not applicable. Process exit codes were defined for config errors instead. |
| 10 | Log injection | No logging exists. Equivalent sink (terminal output of config strings) hardened by rejecting control characters. |
| 11 | Install prerequisites for installed tools | Interpreted as: an installed tool on an unsupported OS looked broken. Now explained. (My interpretation; the audit text was not available.) |
| 12 | KiCad version detection | The earlier generic fix was **insufficient**: real KiCad 7.0.11 headless reported version "06". Fixed properly in real-world validation via `version_command: kicad-cli` and treating non-zero probes as failed. Verified on real KiCad 7.0.11. |
| 13 | Package-name validation | Fixed in config and again in installer. |
| 14 | Root / environment | `sudo` only for non-root; probe uses `LC_ALL=C` and closed stdin. |
| 15 | Atomic config writes | Not applicable: no writes. |
| 16 | pacman partial upgrades | Not applicable: apt only. A test asserts only `install` is ever issued. |
| 17 | Timeouts / repeated checks | Probe bounded and stdin closed; menu no longer re-runs the tool on every keypress. |

## Old failures reproduced (on the original source)

- Closed stdin → `EOFError` traceback; closed stdout pipe → `BrokenPipeError` traceback.
- `min_version: "abc"` → `ValueError`.
- `libfoo 2.4.1 loaded\nKiCad 7.0.10` → version `2.4.1`.
- `apt_package: "-oAPT::Update::Pre-Invoke::=..."` → passed straight to `sudo apt-get install -y`.
- Invalid `tools.json` → raw `JSONDecodeError` traceback.

## Real-world validation

See [VALIDATION_REPORT.md](VALIDATION_REPORT.md) for the exact commands and outputs of the Ubuntu 24.04 validation (real installs of Ngspice and KiCad through the app, root and non-root runs, Python 3.8).
