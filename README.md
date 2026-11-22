# eSim Tool Manager

A small command-line tool manager built for the FOSSEE eSim Semester Long Internship 2026, Task 5.

The purpose of this project is to make it easier to manage external tools used with eSim. Instead of manually checking whether a tool is installed, checking its version, and installing it when it is missing, the tool manager handles these steps from one CLI.

## Problem Statement

eSim works together with external tools such as Ngspice and KiCad. Managing these tools manually can become inconvenient, especially when checking whether a tool is installed, whether its version is suitable, and whether the system is ready to install it.

This project provides a simple Python-based tool manager that can detect supported tools, check their versions, check installation prerequisites, install missing tools, and verify the installation.

## FOSSEE Task 5 Scope

The project focuses on the following parts of the FOSSEE Task 5:

### 1. Tool Installation Management

The tool manager can:

- Detect whether a supported tool is installed.
- Check the system environment before installation.
- Ask the user for confirmation before installing a tool.
- Install supported tools using the system package manager.
- Verify the installation after it completes.
- Check the installed version against the configured minimum version.

### 2. Dependency Checker

The dependency checker verifies the prerequisites needed before installation.

It currently checks:

- Whether the operating system is Linux.
- Whether `apt-get` is available.
- Any tool-specific dependency commands configured in `tools.json`.

If a required prerequisite is missing, the installation process is stopped and the user is informed.

### Version Checking

Version checking is also included because the FOSSEE prototype deliverable requires the project to demonstrate both tool installation and version checking.

The version checker:

1. Runs the installed tool with its configured version command.
2. Extracts the version from the command output.
3. Converts the version into a comparable form.
4. Compares it with the configured minimum version.
5. Reports whether the installed version is compatible.

## Supported Tools

The current version supports:

- Ngspice
- KiCad

Tool information is stored in `tools.json`. This keeps tool data separate from the Python code and makes it easier to add another supported tool later.

## Supported Platform

Automatic installation is currently implemented and tested on:

- Debian/Ubuntu-based Linux systems using `apt`/`apt-get`

The original author reports testing on Ubuntu 24.04.4 LTS in GitHub Codespaces. That run was not reproduced during the later fixes; see [TESTING.md](TESTING.md) for what has actually been run.

Tool detection and version checking may work on other operating systems if the tool executable is available on the system `PATH`, but automatic installation is currently Linux/`apt-get` based.

## Requirements

### Software

- Python 3.8 or newer
- Linux with `apt-get` for the automatic installation feature
- `sudo` privileges for installing packages (not needed when running as root)
- Internet access for downloading packages

The project uses Python's standard library and does not require additional Python packages.

## Usage

```bash
python3 app/main.py
```

The program is interactive. Exit codes: `0` normal exit (including a closed output pipe), `1` unusable `tools.json`, no valid tools, or input closed (EOF), `130` Ctrl-C.

## Configuration: `tools.json`

Each tool needs `name`, `command`, `version_flag`, `min_version`, `apt_package` (all non-empty strings) and optionally `dependencies` (list of command names) and `version_command`. `version_command` names a different executable used to read the version (KiCad: `kicad-cli`, because the `kicad` GUI binary does not support `--version`, see Known limitations); it is tried first and `command` is the fallback. Entries are validated on load:

- `command` and `dependencies` must be plain command names (no paths, spaces or leading `-`).
- `apt_package` must be a valid Debian package name (lowercase, starts with a letter or digit), so it can never be read by `apt-get` as an option.
- `min_version` must look like `34` or `6.0`.
- No field may contain control characters (terminal-escape injection).

An invalid entry is skipped with a warning on stderr; valid entries still load. A missing file or invalid JSON stops the program with a one-line error.

## Running the tests

```bash
python3 -m unittest discover -s tests        # standard library only
python3 -m pytest --cov=app --cov-branch     # optional: pytest and pytest-cov
```

## Known limitations

- Only `apt-get` is supported. There is no pacman/dnf/brew support, and no update/upgrade command.
- There is no log file, no `logs` command, no persistent configuration written by the program and no `version_regex` setting. Nothing in the code writes files.
- The version is read from the first stdout line that contains a version (preferring a line naming the tool), falling back to stderr. A probe that exits non-zero, times out or prints no number gives "Version: Unknown" (the tool is still listed as installed). Verified against real Ngspice 42 and KiCad 7.0.11 on Ubuntu 24.04 only; other releases (for example KiCad 6 or 8) were not tested.
- If `kicad-cli` is missing, the fallback runs the `kicad` GUI binary. On a machine with a display, `kicad --version` does not exit (it opens the GUI), so the probe waits for its 10 s timeout and may open a window.
- A version probe that hangs is stopped after 10 seconds and shown as "Version: Unknown"; the tool is still listed as installed.
- Installation is never run by the automated test suite (`apt-get` is mocked there). Real installs through the app were performed by hand on Ubuntu 24.04; see VALIDATION_REPORT.md.
- The app never runs `apt-get update`. If the package lists are missing or stale the install fails with apt's own error and the app reports failure.
- The full test suite was run on Python 3.12.3 and 3.8.20. Other versions were not tested.
- If stdout cannot encode the check/cross marks, ASCII `[OK]` / `[X]` are printed instead.
- Version numbers beyond digits and dots (for example `7.0.0-rc1`) compare by their numeric prefix only.

