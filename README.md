# eSim Tool Manager

A small command-line tool manager built for the FOSSEE eSim Semester Long Internship 2026, Task 5.

The purpose of this project is to make it easier to manage external tools used with eSim. Instead of manually checking whether a tool is installed, checking its version, and installing it when it is missing, the tool manager handles these steps through a single CLI.

## Problem Statement

eSim works together with external tools such as Ngspice and KiCad. Managing these tools manually can become inconvenient, especially when checking whether a tool is installed, whether its version is suitable, and whether the system is ready to install it.

This project provides a simple Python-based tool manager that can detect supported tools, check their versions, verify installation prerequisites, install missing tools, and verify the installation.

## FOSSEE Task 5 Scope

The project focuses on the following parts of the FOSSEE Task 5 scope:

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

Tool-specific dependencies can be configured through `tools.json`. The current configuration does not define additional tool-specific dependencies for Ngspice or KiCad.

### 3. Version Checking

Version checking is included as an additional capability of this project. It complements tool installation management by allowing users to verify whether an installed tool meets the configured minimum version.

The version checker:

- Runs the installed tool with its configured version command.
- Extracts the version from the command output.
- Converts the version into a comparable form.
- Compares it with the configured minimum version.
- Reports whether the installed version is compatible.

## Supported Tools

The current version supports:

- Ngspice
- KiCad

Tool information is stored in `tools.json`. This keeps tool data separate from the Python code and makes it easier to add another supported tool later.

## Supported Platforms

Automatic installation is currently implemented for:

- Debian/Ubuntu-based Linux systems using `apt-get`.

The project was originally tested on Ubuntu 24.04.4 LTS in GitHub Codespaces, according to the author's validation report. These original real-world results were not independently reproduced during the subsequent audit.

Tool detection and version checking may work on other operating systems if the tool executable is available through the system `PATH`. However, automatic installation is currently Linux/apt-get based.

## Requirements

### Software

- Python 3.8 or newer.
- Linux with `apt-get` for the automatic installation feature.
- `sudo` privileges for installing packages (not needed when running as root).
- Internet access for downloading packages.

The project uses Python's standard library and does not require additional Python packages.

## Usage

Run the application from the project root directory:

```bash
python3 app/main.py
```

The program provides an interactive command-line interface.

### Exit Codes

| Exit Code | Description |
|---|---|
| `0` | Normal exit, including a closed output pipe. |
| `1` | Unusable `tools.json`, no valid tools, or closed input (EOF). |
| `130` | Interrupted using Ctrl-C. |

## Configuration: tools.json

Tool information is maintained in `tools.json`.

Each tool entry requires:

| Field | Description |
|---|---|
| `name` | Display name of the tool. |
| `command` | Executable used to detect the tool. |
| `version_flag` | Argument used to request version information. |
| `min_version` | Minimum acceptable version. |
| `apt_package` | Debian package name used for installation. |

### Optional Fields

| Field | Description |
|---|---|
| `dependencies` | List of additional dependency command names. |
| `version_command` | Alternative executable used to retrieve version information. |

For example, KiCad uses `kicad-cli` because the `kicad` GUI executable does not support the same version-checking behaviour.

When configured, `version_command` is tried first, with `command` used as a fallback.

### Configuration Validation

Configuration entries are validated when `tools.json` is loaded.

- `command` and dependency entries must be plain command names without paths, spaces, or leading hyphens.
- `apt_package` must follow the expected Debian package-name format, starting with a lowercase letter or digit.
- `min_version` must contain a valid numeric version format, such as `3.4` or `6.0`.
- Configuration fields are checked for control characters to reduce the risk of terminal-output manipulation.

An invalid entry is skipped with a warning on stderr, while valid entries can still be loaded.

A missing configuration file or invalid JSON stops the program with a one-line error.

## Running the Tests

Run the standard-library test suite:

```bash
python3 -m unittest discover -s tests
```

For optional pytest execution with coverage:

```bash
python3 -m pytest --cov=app --cov-branch
```

The pytest coverage command requires `pytest` and `pytest-cov`.

The automated installation tests use mocked package-manager operations. They do not perform actual package installations.

Real-world installation and validation results are documented separately in `VALIDATION_REPORT.md`. These results should be distinguished from tests independently reproduced during subsequent audits.

## Known Limitations

- Only `apt-get` is supported for automatic installation. There is no support for pacman, dnf, or Homebrew.
- There is no update or upgrade command.
- There is no log file, logs command, persistent configuration written by the program, or configurable version regex.
- The application does not write files during normal operation.
- Version information is extracted from command output, preferring stdout and falling back to stderr.
- A probe that exits with a non-zero status, times out, or produces no recognisable version returns `Version: Unknown`. The tool is still listed as installed.
- The application was originally tested with Ngspice 42 and KiCad 7.0.11 on Ubuntu 24.04.4 LTS, according to the author's validation report. Other releases, including KiCad 6 and 8, were not verified in that report.
- On macOS, KiCad executables may be located inside the application bundle and may not be available through `PATH`. Consequently, automatic detection may report KiCad as not installed even when the application is present.
- If `kicad-cli` is unavailable, the fallback uses the `kicad` GUI executable. On systems with a display, running `kicad --version` may open the GUI instead of returning version information. The probe is stopped after its 10-second timeout.
- A version probe that hangs is stopped after 10 seconds and reported as `Version: Unknown`. The tool is still listed as installed.
- The application does not run `apt-get update`. If package lists are missing or outdated, installation may fail with an error returned by apt.
- The full test suite was reported as passing on Python 3.12.3 and Python 3.8.20. Other Python versions have not been verified.
- On operating systems where automatic installation is unsupported, Linux-specific dependency checks are not performed. Tool-specific dependency results should not be interpreted as verified on those systems.
- If stdout cannot encode the check and cross marks, ASCII `[OK]` and `[X]` are printed instead.
- Version comparisons use numeric components. Versions containing suffixes, such as `7.0.0-rc1`, are compared using their numeric prefix only.

## Project Structure

```text
eSim-Tool-Manager/
│
├── app/
│   ├── main.py
│   ├── installer.py
│   ├── detector.py
│   ├── dependency_checker.py
│   ├── version_checker.py
│   └── tools.py
│
├── tests/
│   ├── test_main.py
│   ├── test_installer.py
│   ├── test_detector.py
│   ├── test_dependency_checker.py
│   ├── test_version_checker.py
│   ├── test_regressions.py
│   └── test_real_world.py
│
├── tools.json
├── README.md
├── DESIGN.md
├── TESTING.md
├── VALIDATION_REPORT.md
└── CONTRIBUTING.md
```
