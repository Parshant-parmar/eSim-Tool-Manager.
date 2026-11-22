# Contributing

## Setup

Python 3 standard library only. Optional for coverage: `pip install pytest pytest-cov`.

```bash
python3 -m unittest discover -s tests
```

## Rules

1. Do not delete or weaken existing tests. If behaviour intentionally changes, edit the test minimally and list it in `TESTING.md` with the reason.
2. Every bug fix needs a regression test that fails on the old code. Prefer real subprocesses with fake executables over mocking `subprocess.run`; see `FakeBinDir` in `tests/test_regressions.py`.
3. Never run a real `apt-get install` from tests.
4. Do not claim real-world results you did not obtain. Say in `TESTING.md` what was mocked.
5. Keep modules small. Config values are validated in `tools.py`; anything passed to a command line must be validated and passed as a list (never `shell=True`).

## Adding a tool

Add an entry to `tools.json` with `name`, `command`, `version_flag`, `min_version`, `apt_package`, `dependencies`. `python app/main.py` prints a warning to stderr for any entry that fails validation.
