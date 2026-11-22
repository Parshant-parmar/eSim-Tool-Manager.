# Design Document — eSim Tool Manager

## 1. Overview

The eSim Tool Manager is a command-line Python application created for the FOSSEE eSim Semester Long Internship 2026, Task 5.

The purpose of the project is to make it easier to manage external tools used with eSim. The current implementation supports Ngspice and KiCad and can detect whether they are installed, check their versions, check installation prerequisites, install missing tools, and verify the installation afterwards.

The project is intentionally kept small and procedural. Each major responsibility is placed in a separate module so that the code is easier to understand, test, and maintain.

## 2. FOSSEE Task 5 Scope

FOSSEE Task 5 provides six possible requirement areas, of which any two need to be addressed.

This implementation focuses on:

1. **Tool Installation Management**
2. **Dependency Checker**

Version checking is also included because the prototype deliverable explicitly requires the project to demonstrate both tool installation and version checking.

The application uses a command-line interface rather than a graphical interface.

## 3. Architecture

The project is divided into small modules, with each module having a specific responsibility.

```text
                         main.py
                           |
                           v
                    tools.py
                 Tool Registry
                           |
                           v
                    detector.py
               Tool Detection
                + Version Reading
                           |
                           v
               version_checker.py
                Version Comparison
                           |
                           v
             dependency_checker.py
               Dependency Checking
                           |
                           v
                  installer.py
                    Installation
                           |
                           v
                  Verification
                           |
              +------------+-------------+
              |                          |
              v                          v
        detector.py            version_checker.py
       Check executable        Check installed version
```

The diagram shows the order in which `main.py` uses the modules, not a chain of calls between them: `main.py` is the only orchestrator and calls each module directly. During installation the actual sequence is: dependency check (`dependency_checker.py`), user confirmation, `installer.py`, then verification (`detector.py` + `version_checker.py` + a second dependency check). Modules do share a few small helpers by import (`dependency_checker.py` uses `running_as_root` from `installer.py`; `detector.py` uses `extract_version_number` from `version_checker.py`; `installer.py` uses `is_valid_package_name` from `tools.py`; `tools.py` uses `is_valid_version_string` from `version_checker.py`), but none of them drives another module's workflow.

## 4. Behaviour decisions

**Installed vs. version-readable.** "Installed" means the executable is on `PATH` (`shutil.which`). A tool whose version cannot be read or parsed is still installed; it is shown as "Version: Unknown" with Compatibility FAIL and a reason.

**Version selection (`detector.py`).** The probe runs with `LC_ALL=C`, stdin closed and a 10 s timeout. A tool may set `version_command` (KiCad uses `kicad-cli`); it is tried first and `command` is the fallback. A probe that exits non-zero is treated as failed: its output is an error message, not a version (headless `kicad --version` exits 255 with a GTK error containing a clock time that used to be parsed as version "06"). stdout is preferred; stderr is used only if stdout has no version. Within a stream, a line mentioning the tool's command or name wins over unrelated lines (library or GTK warnings). stdout and stderr are never concatenated before parsing.

**Configuration (`tools.py`).** `load_tools` validates each entry (types, command and package-name patterns, `min_version`, control characters). Bad entries are skipped with a stderr warning; a missing or unparseable file raises `ToolConfigError`, which `main()` turns into exit code 1.

**Installation (`installer.py`).** The package name is validated again immediately before `apt-get install -y <package>` (defence in depth). `sudo` is prefixed only for non-root users; the dependency checker likewise only requires `sudo` for non-root users. Only `install` is ever issued, never `upgrade`, `dist-upgrade` or any index-refresh-then-install sequence.

**Verification (`main.verify_and_report`).** After a successful install it checks (1) the executable is found, (2) the version parses and satisfies `min_version`, (3) system and tool dependencies pass. It returns `True` only if all three pass, and `perform_installation` returns that result.

**Menu.** Tool status (which runs the tool) is computed once when the menu opens and refreshed only after an install. Compatibility PASS/FAIL, the required version and, on failure, the reason are always displayed for installed tools. For an installed tool, "Check Dependencies" explains that failed package-manager prerequisites only matter for (re)installing.

**Process exit (`main.run`).** BrokenPipeError (output piped to `head`) exits 0 quietly; EOF on input exits 1 with a message; Ctrl-C exits 130. With buffered stdout (the normal case when output is a pipe) `input()` can swallow a failed prompt flush and leave text in the buffer, so the EOF and Ctrl-C paths also flush stdout through a guarded helper; if the reader has gone away the leftovers are discarded (stdout is pointed at devnull), preventing `Exception ignored ... BrokenPipeError` and exit status 120 at interpreter shutdown. Exit codes 1 and 130 are unchanged.

**Tool-specific dependencies (`tools.json`).** The `dependencies` list holds *command names* that must be on `PATH` (checked with `shutil.which`). The shipped Ngspice and KiCad entries leave it empty on purpose. On Ubuntu 24.04 (`apt-cache depends`), `ngspice` depends only on shared libraries (libc6, libedit2, libx11-6, libxaw7, ...) and `kicad` on shared libraries plus `python3` and `libngspice0`; `apt-get install` resolves all of these automatically, and none of them is a command the user must provide beforehand. The one command dependency, `python3`, is already present because the manager itself runs on it. Listing library packages or the ngspice binary (which `kicad` does not need as a command) would add checks that do not correspond to a real prerequisite. The Dependency Checker requirement is met by the system prerequisites (Linux, `apt-get`, root or `sudo`) plus the generic per-tool mechanism, which is exercised by tests with fake commands. A tool that does need a separate command can declare it in `dependencies` without code changes.

## 5. Out of scope / not implemented

Update command, log file, persistent config writes, `version_regex`, non-apt package managers. Items in the audit that concern these were found not applicable to this codebase and no such features were added; see TESTING.md.

