import os
import shutil
import subprocess

from version_checker import extract_version_number

VERSION_TIMEOUT_SECONDS = 10


def is_installed(tool):
    path = shutil.which(tool["command"])
    return path is not None


def _pick_version_text(stdout, stderr, tool):
    """Choose the text most likely to hold the tool's own version.

    stdout is preferred; stderr is only consulted when stdout has no version
    at all. Within a stream, a line that mentions the tool is preferred over
    unrelated lines (for example GTK or library warnings). stdout and stderr
    are never blindly concatenated.
    """
    hints = {str(tool.get("command", "")).lower(), str(tool.get("name", "")).lower()}
    hints.discard("")

    for stream in (stdout, stderr):
        lines = [line for line in (stream or "").splitlines()
                 if extract_version_number(line) is not None]
        if not lines:
            continue
        for line in lines:
            if any(hint in line.lower() for hint in hints):
                return line.strip()
        return lines[0].strip()

    return ((stdout or "") + (stderr or "")).strip()


def _run_version_probe(tool, command, env):
    """Run one probe. Returns the chosen version text, or None if the probe
    failed (error, timeout, non-zero exit) or printed no version."""
    try:
        result = subprocess.run(
            [command, tool["version_flag"]],
            capture_output=True,
            text=True,
            timeout=VERSION_TIMEOUT_SECONDS,
            stdin=subprocess.DEVNULL,
            env=env,
        )
    except Exception:
        # Includes TimeoutExpired, OSError and decoding problems.
        return None

    # Output of a failed probe is an error message, not a version. (Headless,
    # `kicad --version` exits 255 with "06:31:31: Error: Unable to initialize
    # GTK+..." and the clock's hour used to be parsed as the version.)
    if result.returncode != 0:
        return None

    text = _pick_version_text(result.stdout, result.stderr, tool)
    return text if extract_version_number(text) is not None else None


def get_installed_version(tool):
    if not is_installed(tool):
        return None

    # Stable output regardless of the user's locale, and never let the probe
    # wait on (or consume) the terminal.
    env = dict(os.environ)
    env["LC_ALL"] = "C"

    # A tool may name a dedicated command for reporting its version
    # (KiCad: the GUI binary needs a display, `kicad-cli` does not). It is
    # tried first; the main command is the fallback (e.g. KiCad 6 has no CLI).
    candidates = []
    version_command = tool.get("version_command")
    if version_command and shutil.which(version_command):
        candidates.append(version_command)
    candidates.append(tool["command"])

    for command in candidates:
        text = _run_version_probe(tool, command, env)
        if text is not None:
            return text

    return None
