# Real-World Validation Report: eSim Tool Manager

Environment: Ubuntu 24.04.5 LTS, x86_64, 4 GB RAM, sandbox with network access to the Ubuntu archive.
Run as root (uid 0) unless stated. `sudo` was **not** installed initially.
Python 3.12.3 (system) and 3.8.20 (fetched with `uv`).
Date of run: 2026-11-21.

All outputs below were copied from actual command runs, trimmed only where marked `[...]`
(long apt download/unpack lines were filtered out).

## Verdict

**Ready for submission as a working Task 5 prototype (Tool Installation Management +
Dependency Checker, with version checking), with the limitations listed at the end.**
Real installs of Ngspice and KiCad through the app succeeded, were independently verified,
and the validation found and fixed two real bugs, one of them significant (KiCad version
misdetection) that no mocked test could have caught.

---

## 1. Summary table

| # | Check | Result |
|---|---|---|
| 1 | Repository inspection | Done: 7 source files, 7 test files, 5 docs, `tools.json` |
| 2 | Install Ngspice through the app | PASS (root, and non-root via sudo) |
| 3 | Install KiCad through the app | PASS (root). Initially exposed bug RW-1, then fixed |
| 4 | Executables actually work | PASS: Ngspice batch simulation; KiCad netlist and PDF export, GUI starts under Xvfb |
| 5 | App detects true versions | PASS after fix: Ngspice 42, KiCad 7.0.11 (KiCad showed `06` before the fix) |
| 6 | Dependency checking | PASS (root, non-root with and without sudo, missing tool dependency) |
| 7 | Root and non-root execution | PASS (see section 7) |
| 8 | Python 3.8 compatibility | PASS: all 123 tests and the app on 3.8.20 |
| 9 | Full test suite | 123 passed, 0 failed, 0 skipped (108 earlier + 15 new) |
| 10 | Reproducible bugs | 2 found, 2 fixed, regression tests added |

## 2. Repository inspection

```
$ find . -type f | sort
./CONTRIBUTING.md  ./DESIGN.md  ./README.md  ./TESTING.md
./app/{dependency_checker,detector,installer,main,tools,version_checker}.py
./tests/{test_dependency_checker,test_detector,test_installer,test_main,
         test_regressions,test_version_checker,test_real_world}.py
./tools.json
```
Baseline before any change: `python3 -m unittest discover -s tests` -> `Ran 108 tests ... OK`.
Pre-install state: `which ngspice kicad` -> neither found. `which sudo` -> not found.

## 3. Installing Ngspice through the app (root)

Privilege explanation given beforehand: as uid 0 the app runs `apt-get install -y ngspice`
without sudo (by design).

```
$ printf '1\n2\ny\n3\nq\n' | python3 app/main.py
[...]
Ngspice can be installed on this system.
Install Ngspice? [y/n]:
The following command will be run to install the tool:
apt-get install -y ngspice
[...]
The following NEW packages will be installed:
  libxft2 ngspice
0 upgraded, 2 newly installed, 0 to remove and 19 not upgraded.
Need to get 4457 kB of archives.
[...]
Executable: FOUND ✓
Version: 42 ✓
Dependencies: PASS ✓

✓ Ngspice installed successfully.
app exit code: 0
```

### Independent verification (not via the app)

```
$ dpkg-query -W ngspice          -> ngspice 42+ds-3build1 install ok installed
$ ngspice -v
** ngspice-42 : Circuit level simulation program
$ ngspice -b rc.cir      (5 V DC source, R=1k, C=1u, .op)
        out        5.000000e+00
        in         5.000000e+00
        v1#branch  0.000000e+00          <- physically correct DC operating point
```
App's detector on the real binary: text `'** ngspice-42 : Circuit level simulation program'`,
parsed `42`, `(True, 'Installed version 42 meets the minimum required version 34.')`.

## 4. Installing KiCad through the app, and bug RW-1

`apt-get install -s kicad` (simulate) first: 39 new packages. Real install:
`117 MB` downloaded, `721 MB` on disk.

First run (code as received from the previous session):

```
Executable: FOUND ✓
Version: 06 ✓                       <-- WRONG. Installed KiCad is 7.0.11
Dependencies: PASS ✓
✓ KiCad installed successfully.
```

Investigation:

```
$ dpkg-query -W kicad                -> kicad 7.0.11+dfsg-1build4
$ kicad --version      (no display)  -> rc=255
  [stderr] 06:31:31: Error: Unable to initialize GTK+, is DISPLAY set properly?
$ kicad-cli --version                -> 7.0.11
$ xvfb-run -a kicad --version        -> "Unknown long option 'version'"  (and the GUI keeps
                                        running until killed: rc=124)
```

Root cause: the shipped config probed `kicad --version`. That is the GUI binary: headless it
fails with an error containing a clock time (`06` was parsed as the version); with a display it
does not support `--version` at all. The earlier "KiCad detection fix" was never tested against
real output and was insufficient. The PASS was luck (6 >= 6.0); with `min_version` 7.0 it would
have been a false FAIL on a correct install, and post-install verification printed a fabricated
version.

### Fix (minimal)
- `detector.py`: a probe that exits non-zero is treated as failed (its output is an error
  message); optional `version_command` is tried first, `command` is the fallback.
- `tools.py`: validate `version_command` as a plain command name.
- `tools.json`: KiCad gets `"version_command": "kicad-cli"`.
- Tests written first and shown failing against the old code (9 of 11 failed; one of those was a bug in my own test helper, fixed), then passing.

### After the fix (real KiCad)

```
$ printf '2\n2\n3\nq\n' | python3 app/main.py      # KiCad -> Check Version
KiCad Version Check
Installed: YES ✓
Version: 7.0.11
Required: >= 6.0
Compatibility: PASS ✓
```

### Clean end-to-end rerun with the final code
`apt-get remove -y kicad ngspice`, then one app session installing both as root:

```
Executable: FOUND ✓   Version: 42 ✓       Dependencies: PASS ✓   ✓ Ngspice installed successfully.
Executable: FOUND ✓   Version: 7.0.11 ✓   Dependencies: PASS ✓   ✓ KiCad installed successfully.
Installed supported tools:
1. Ngspice ✓
2. KiCad ✓
```
Final independent state: `ngspice 42+ds-3build1`, `kicad 7.0.11+dfsg-1build4`, `kicad-cli --version` -> `7.0.11`.

### KiCad actually works

```
$ kicad-cli sch export netlist t.kicad_sch -o t.net     rc=0   (header: Eeschema 7.0.11+dfsg-1build4)
$ kicad-cli sch export pdf t.kicad_sch -o t.pdf         "Plotted to 't.pdf'."  rc=0
$ file t.pdf                                            PDF document, version 1.5, 1 page(s)
$ timeout 12 xvfb-run -a kicad                          exit=124 (GUI still running when timeout stopped it)
```
(My `kicad-cli sch erc` attempt failed: that subcommand exists only in KiCad 8+; not an app issue.)

## 5. Dependency checking (real)

```
uid: 0 | running_as_root(): True
ngspice -> ([], [])
kicad   -> ([], [])
with missing dep -> ([], ['Required dependency not found: definitely_not_a_real_dependency_xyz'])
```
In the interactive menu, for Ngspice -> Check Dependencies:
`System / package-manager prerequisites: OK` and `Tool-specific dependencies: OK`.

## 6. Failure scenarios (real apt)

```
apt-get install -y no-such-package-xyz-12345
E: Unable to locate package no-such-package-xyz-12345
Installation command failed with exit code 100.      install_tool returned: False

install_tool({'apt_package': '-oAPT::Update::Pre-Invoke::=touch /tmp/pwn'})
Refusing to install: '...' is not a valid package name.   returned False; /tmp/pwn exists: False
```

## 7. Root and non-root

| Scenario | Command | Actual result |
|---|---|---|
| root, install | app as uid 0 | `apt-get install -y ngspice` (no sudo), success |
| non-root, **no sudo installed** | `su -s /bin/bash nobody -c "... python3 app/main.py"` | `sudo was not found. Installing packages requires sudo privileges.` then `Installation cancelled.`; no apt command attempted |
| non-root, detection | same user | KiCad 7.0.11 detected and version-checked correctly |
| non-root, sudo present | user `esimtest` with `NOPASSWD` sudoers (test scaffolding; `apt-get install -y sudo`, `useradd`, `/etc/sudoers.d/esimtest`) | `sudo apt-get install -y ngspice` -> `✓ Ngspice installed successfully.`, Version 42 |
| test suite as non-root | `su -s /bin/bash esimtest -c "python3 -B -m unittest discover -s tests"` | `Ran 123 tests ... OK` |

Not tested: a non-root user whose sudo requires a password (interactive prompt).

## 8. Python 3.8

```
$ uv python install 3.8          -> Installed Python 3.8.20
$ python3.8 -m unittest discover -s tests         -> Ran 123 tests ... OK
$ python3.8 -W error::ResourceWarning -m unittest ... -> Ran 123 tests ... OK
$ printf '1\n2\n3\nq\n' | python3.8 app/main.py   -> Ngspice: Version 42, Compatibility PASS ✓
```

## 9. Complete test suite

```
$ python3 -m pytest -q -rs --cov=app --cov-branch
123 passed in 1.34s
TOTAL  465 stmts, 15 missed, 180 branches, 9 partial  -> 96%
```
- Passed/failed/skipped: **123 / 0 / 0** (3.12 root, 3.12 non-root, 3.8).
- The 5 original test files are unchanged from the upload except two uid-pin decorators
  (documented in TESTING.md). No test was deleted or weakened.
- "108-test suite" in the request: it had 108 tests at the start; it now has 123.

## 10. Bugs

| ID | Bug | Reproduction | Status |
|---|---|---|---|
| RW-1 | KiCad version misdetected (`06`, fabricated version, false PASS/FAIL); `kicad --version` unusable on KiCad 7.0.11 even with a display | Section 4 | **Fixed**; 12 tests (9 failed pre-fix), plus real-binary test |
| RW-2 | `UnicodeEncodeError` crash when stdout can't encode `✓`/`✗` (`PYTHONIOENCODING=ascii`, legacy locales) | `echo q \| PYTHONIOENCODING=ascii python3 app/main.py` | **Fixed**: ASCII `[OK]` / `[X]` fallback; 3 tests (2 failed pre-fix) |
| T-1 | Own test left files unclosed (`ResourceWarning`) | Python 3.8 run | Fixed (test hygiene) |

## 11. Remaining limitations (not fixed)

1. **KiCad fallback can hang/open a GUI.** If `kicad-cli` is missing (e.g. KiCad 6), the fallback
   runs `kicad --version`; with a display that opens the GUI and waits for the 10 s timeout. Untested on KiCad 6.
2. **Tested versions only:** Ngspice 42 and KiCad 7.0.11 (Ubuntu 24.04 packages). KiCad 8/9 and
   other Ngspice builds were not tested.
3. The app never runs `apt-get update`; stale or empty package lists produce apt's own failure.
4. A tool that exits non-zero for a valid `--version` would now be shown as "Unknown".
5. Not tested: password-required sudo prompt, non-Debian systems, macOS/Windows (the app reports
   unsupported), real network failure mid-install, installing while another apt process holds the lock.
6. The configured `min_version` values (34, 6.0) are project defaults, not official eSim requirements.
7. Task 5 text itself was not available to me; "compliance" here means the repo's stated scope
   (installation management + dependency checker, with version checking) works as demonstrated.
8. The sandbox's apt candidates are Ubuntu's; the real eSim project may require different versions.

## 12. Cleanup note
Test scaffolding left in this sandbox only (not in the repo): user `esimtest`,
`/etc/sudoers.d/esimtest`, the `sudo` package (`xvfb` was already installed), `/tmp/kt`, `/tmp/rc.cir`.
