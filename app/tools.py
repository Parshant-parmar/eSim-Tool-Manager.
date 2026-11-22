import json
import re
import sys
from pathlib import Path

from version_checker import is_valid_version_string

REQUIRED_STRING_FIELDS = ("name", "command", "version_flag", "min_version", "apt_package")

# Debian package-name policy: lowercase alphanumerics plus + - . and
# starting with an alphanumeric (so a name can never look like an option).
PACKAGE_NAME_PATTERN = re.compile(r"[a-z0-9][a-z0-9+.\-]*")
COMMAND_NAME_PATTERN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+\-]*")


class ToolConfigError(Exception):
    """tools.json is missing, unreadable, or not usable at all."""


def is_valid_package_name(name):
    return isinstance(name, str) and PACKAGE_NAME_PATTERN.fullmatch(name) is not None


def has_control_characters(text):
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in text)


def validate_tool(key, tool):
    """Return a list of problems with one tool entry (empty list = valid)."""
    if not isinstance(tool, dict):
        return [f"entry must be an object, got {type(tool).__name__}"]

    problems = []
    for field in REQUIRED_STRING_FIELDS:
        if field not in tool:
            problems.append(f"missing field {field!r}")
        elif not isinstance(tool[field], str) or not tool[field].strip():
            problems.append(f"field {field!r} must be a non-empty string")
        elif has_control_characters(tool[field]):
            problems.append(f"field {field!r} contains control characters")

    if problems:
        return problems

    if not COMMAND_NAME_PATTERN.fullmatch(tool["command"]):
        problems.append("field 'command' must be a plain command name (no paths, spaces or leading '-')")
    if not is_valid_package_name(tool["apt_package"]):
        problems.append("field 'apt_package' is not a valid Debian package name")
    if not is_valid_version_string(tool["min_version"]):
        problems.append("field 'min_version' must look like '34' or '6.0'")

    if "version_command" in tool:
        version_command = tool["version_command"]
        if not isinstance(version_command, str) or not COMMAND_NAME_PATTERN.fullmatch(version_command):
            problems.append("field 'version_command' must be a plain command name")

    dependencies = tool.get("dependencies", [])
    if not isinstance(dependencies, list) or not all(
        isinstance(d, str) and COMMAND_NAME_PATTERN.fullmatch(d) for d in dependencies
    ):
        problems.append("field 'dependencies' must be a list of plain command names")

    return problems


def load_tools(tools_file=None):
    if tools_file is None:
        project_root = Path(__file__).resolve().parent.parent
        tools_file = project_root / "tools.json"

    try:
        with open(tools_file, "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        raise ToolConfigError(f"Configuration file not found: {tools_file}")
    except (OSError, UnicodeDecodeError) as error:
        raise ToolConfigError(f"Cannot read {tools_file}: {error}")
    except json.JSONDecodeError as error:
        raise ToolConfigError(f"{tools_file} is not valid JSON: {error}")

    if not isinstance(data, dict):
        raise ToolConfigError(f"{tools_file} must contain a JSON object at the top level.")

    tools = {}
    for key, value in data.items():
        if key.startswith("_"):
            continue
        problems = validate_tool(key, value)
        if problems:
            # One bad entry must not hide the valid ones.
            for problem in problems:
                print(f"Warning: ignoring tool {key!r}: {problem}", file=sys.stderr)
            continue
        tools[key] = value

    return tools
