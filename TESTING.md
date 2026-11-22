# Testing — eSim Tool Manager

## 1. Running Tests

The project uses Python's `unittest` framework for automated testing.

Run the test suite using:

```bash
python3 -m unittest discover -s tests
```

For test coverage, install `pytest` and `pytest-cov`, then run:

```bash
python3 -m pytest --cov=app --cov-branch
```

## 2. Test Environment

The application was tested under the following environments:

- Ubuntu 24.04.5
- Python 3.12.3
- Python 3.8.20
- Root and unprivileged user environments
- Ngspice 42
- KiCad 7.0.11

Tests were also executed on a system without Ngspice and KiCad installed to verify environment-dependent behaviour.

## 3. Test Results and Coverage

The final test runs produced the following results:

| Environment | Result |
|---|---|
| Python 3.12.3, root | 123 passed |
| Python 3.12.3, unprivileged user | 123 passed |
| Python 3.8.20 | 123 passed |
| Python 3.12.3, Ngspice and KiCad absent | 121 passed, 2 skipped |

The two skipped tests are real-world tests for Ngspice and KiCad. They are skipped automatically when the respective tools are not installed.

### Code Coverage

**Overall line and branch coverage of `app/`: 96%**

| Module | Coverage |
|---|---:|
| `main.py` | 93% |
| `tools.py` | 97% |
| `dependency_checker.py` | 97% |
| Other modules | 100% |

## 4. Types of Tests

The test suite includes:

- **Unit Tests:** Test individual modules and functions, including installation, dependency checking, configuration validation and version comparison.
- **Regression Tests:** Verify that previously discovered bugs remain fixed.
- **Subprocess Tests:** Execute real subprocesses to test version detection, timeouts, input handling and closed output pipes.
- **Real-World Tests:** Test the application against actual Ngspice and KiCad installations.

## 5. Mocked vs. Real Testing

### Mocked Testing

The following components are mocked to avoid modifying the actual system during automated tests:

- `apt-get` installation commands.
- Platform detection.
- Executable lookup.
- Root privilege detection.
- User input.

No real package installation is performed by the automated installer tests.

### Real Testing

The following operations use actual processes or system resources:

- Version detection using temporary executable scripts.
- Configuration loading using temporary JSON files.
- Application execution with closed standard input and output pipes.
- Detection of fake executables through a temporary `PATH`.
- Version and compatibility checks against installed Ngspice and KiCad binaries.

## 6. Regression Testing

Additional regression tests were introduced to cover issues discovered during development and validation.

These include:

- Incorrect version detection from unrelated command output.
- Handling of invalid minimum version values.
- Invalid tool configurations.
- Unsafe package names.
- Failed installation and post-installation verification.
- Missing installation prerequisites.
- Version detection failures.
- Closed standard input and output pipes.
- Process interruptions and error handling.

The regression tests help ensure that previously fixed issues do not reappear.

## 7. Original Test Preservation

The repository originally contained 48 tests across five test files.

All 48 original tests remain present. Two tests were adjusted to account for the updated root and non-root installation behaviour.

No original assertions were weakened or removed.

The updated test suite also includes:

- 60 additional regression tests in `tests/test_regressions.py`.
- 15 real-world tests in `tests/test_real_world.py`.

## 8. Real-World Validation

Ngspice and KiCad were installed and tested on Ubuntu 24.04.5.

The application was verified for:

- Detecting installed tools.
- Reading and checking installed versions.
- Checking installation prerequisites.
- Installing missing tools through the application.
- Verifying installations after completion.

Additional validation was performed using root and unprivileged user environments.

For exact commands, execution outputs and installation details, see [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

## 9. Testing Limitations

The automated test suite has the following limitations:

- Real installation tests are not performed automatically to avoid modifying the system.
- Real-world tests depend on Ngspice and KiCad being installed.
- Non-Linux operating systems have not been tested.
- Compatibility with other Ngspice and KiCad releases has not been verified.

The application currently targets Linux systems using `apt-get`.
