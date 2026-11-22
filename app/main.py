import os
import sys

from tools import load_tools, ToolConfigError
from detector import is_installed, get_installed_version
from version_checker import extract_version_number, is_version_compatible
from dependency_checker import check_dependencies
from installer import install_tool


def _mark(symbol, fallback):
    """Use the symbol only if stdout's encoding can represent it."""
    encoding = getattr(sys.stdout, "encoding", None) or "ascii"
    try:
        symbol.encode(encoding)
    except (UnicodeEncodeError, LookupError):
        return fallback
    return symbol


MARK_PASS = _mark("\u2713", "[OK]")
MARK_FAIL = _mark("\u2717", "[X]")


def split_by_installation_status(tool_list):
    installed_tools = []
    missing_tools = []
    for tool in tool_list:
        if is_installed(tool):
            installed_tools.append(tool)
        else:
            missing_tools.append(tool)
    return installed_tools, missing_tools


def get_tool_status_lists(tools):
    tool_list = list(tools.values())
    return split_by_installation_status(tool_list)


def print_startup_screen(installed_tools, missing_tools):
    print("========================================")
    print("        Welcome to eSim Tool Manager")
    print("========================================")
    print()
    print("Checking supported eSim tools...")
    print()

    print("Installed supported tools:")
    if installed_tools:
        number = 1
        for tool in installed_tools:
            print(f"{number}. {tool['name']} {MARK_PASS}")
            number = number + 1
    else:
        print("No supported eSim tools detected.")
    print()

    if missing_tools:
        print("Tools available for installation:")
        number = len(installed_tools) + 1
        for tool in missing_tools:
            print(f"{number}. {tool['name']}")
            number = number + 1
        print()
    else:
        print("All supported tools are installed.")
        print()


def get_selection(numbered_list):
    while True:
        choice = input("Select a tool (or 'q' to quit): ")
        if choice.lower() == "q":
            return None
        if choice.isdigit():
            number = int(choice)
            if 1 <= number <= len(numbered_list):
                return numbered_list[number - 1]
        print("Invalid input. Please enter a valid number from the list.")


def get_tool_status(tool):
    installed = is_installed(tool)
    status = {"installed": installed}

    if installed:
        version_text = get_installed_version(tool)
        version_number = extract_version_number(version_text)
        compatible, message = is_version_compatible(version_text, tool["min_version"])
        status["version_number"] = version_number
        status["compatible"] = compatible
        status["message"] = message

    return status


def print_tool_status(tool, status):
    print()
    print(tool["name"])
    print("-" * 32)

    if status["installed"]:
        print("Status: Installed")
        if status["version_number"]:
            print("Version:", status["version_number"])
        else:
            print("Version: Unknown (could not parse version output)")
        print("Required: >=", tool["min_version"])
        if status["compatible"]:
            print("Compatibility: PASS", MARK_PASS)
        else:
            print("Compatibility: FAIL", MARK_FAIL)
            if status.get("message"):
                print(status["message"])
    else:
        print("Status: Not Installed")


def show_dependency_check(tool):
    system_issues, tool_issues = check_dependencies(tool)

    print()
    print("System / package-manager prerequisites:")
    if system_issues and is_installed(tool):
        # The tool is already present, so installer prerequisites are not a
        # defect of this tool; they only matter for installing it again.
        print("(Only needed to install or reinstall; the tool is already installed.)")
    if system_issues:
        for issue in system_issues:
            print("-", issue)
    else:
        print("OK")

    print()
    print("Tool-specific dependencies:")
    if tool_issues:
        for issue in tool_issues:
            print("-", issue)
    else:
        print("OK")


def show_version_check(tool):
    executable_found = is_installed(tool)

    print()
    print(f"{tool['name']} Version Check")
    print("-" * 32)

    if not executable_found:
        print("Installed: NO", MARK_FAIL)
        return

    print("Installed: YES", MARK_PASS)

    version_text = get_installed_version(tool)
    version_number = extract_version_number(version_text)
    compatible, message = is_version_compatible(version_text, tool["min_version"])

    if version_number:
        print("Version:", version_number)
    else:
        print("Version: Unknown (could not parse version output)")

    print("Required: >=", tool["min_version"])

    if compatible:
        print("Compatibility: PASS", MARK_PASS)
    else:
        print("Compatibility: FAIL", MARK_FAIL)
        print(message)


def verify_and_report(tool):
    executable_found = is_installed(tool)

    if not executable_found:
        print("Executable: NOT FOUND", MARK_FAIL)
        print()
        print("Installation completed, but verification failed.")
        print()
        print("Reason:")
        print(f"- {tool['name']} executable could not be found after installation.")
        return False

    print("Executable: FOUND", MARK_PASS)

    version_text = get_installed_version(tool)
    version_number = extract_version_number(version_text)
    compatible, message = is_version_compatible(version_text, tool["min_version"])

    if version_number:
        if compatible:
            print("Version:", version_number, MARK_PASS)
        else:
            print("Version:", version_number, MARK_FAIL)
    else:
        print("Version: Unknown", MARK_FAIL)

    system_issues, tool_issues = check_dependencies(tool)
    dependencies_ok = len(system_issues) == 0 and len(tool_issues) == 0

    if dependencies_ok:
        print("Dependencies: PASS", MARK_PASS)
    else:
        print("Dependencies: FAIL", MARK_FAIL)

    print()

    if compatible and dependencies_ok:
        print(MARK_PASS, tool["name"], "installed successfully.")
        return True
    else:
        print("Installation completed, but verification failed.")
        print()
        print("Reason:")
        if not compatible:
            print("-", message)
        if not dependencies_ok:
            for issue in system_issues + tool_issues:
                print("-", issue)
        return False


def perform_installation(tool):
    print()
    print("Checking system compatibility...")
    print("Checking installation prerequisites...")
    print()

    system_issues, tool_issues = check_dependencies(tool)

    if system_issues:
        for issue in system_issues:
            print(issue)
        print("Installation cancelled.")
        return False

    if tool_issues:
        print(f"Cannot install {tool['name']} because of missing dependencies:")
        for issue in tool_issues:
            print("-", issue)
        print("Installation cancelled.")
        return False

    print(f"{tool['name']} can be installed on this system.")
    answer = input(f"Install {tool['name']}? [y/n]: ")
    if answer.lower() != "y":
        print("Installation cancelled.")
        return False

    print()
    print(f"Installing {tool['name']}...")
    print()

    success = install_tool(tool)

    print()

    if not success:
        print(f"Installation of {tool['name']} failed.")
        return False

    print("Installation command completed.")
    print()
    print("Verifying...")
    print()

    return verify_and_report(tool)


def tool_menu(tool):
    # The status (which runs the tool to read its version) is computed once and
    # only refreshed after an install, not on every keypress.
    status = get_tool_status(tool)
    while True:
        print_tool_status(tool, status)
        print()

        if status["installed"]:
            print("1. Check Dependencies")
            print("2. Check Version")
            print("3. Back")
            choice = input("\nChoose: ")
            if choice == "1":
                show_dependency_check(tool)
            elif choice == "2":
                show_version_check(tool)
            elif choice == "3":
                return
            else:
                print("Invalid choice.")
        else:
            print("1. Check Dependencies")
            print("2. Install")
            print("3. Back")
            choice = input("\nChoose: ")
            if choice == "1":
                show_dependency_check(tool)
            elif choice == "2":
                perform_installation(tool)
                status = get_tool_status(tool)
            elif choice == "3":
                return
            else:
                print("Invalid choice.")


def main():
    try:
        tools = load_tools()
    except ToolConfigError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    while True:
        installed_tools, missing_tools = get_tool_status_lists(tools)
        print_startup_screen(installed_tools, missing_tools)

        numbered_list = installed_tools + missing_tools
        if not numbered_list:
            print("No valid tools are configured in tools.json.")
            return 1

        selected_tool = get_selection(numbered_list)
        if selected_tool is None:
            print()
            print("Exiting eSim Tool Manager. Goodbye!")
            break

        print()
        print("You selected:", selected_tool["name"])
        tool_menu(selected_tool)

    return 0


def _silence_stdout():
    """Point stdout at devnull so interpreter shutdown cannot raise again."""
    try:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
    except (OSError, ValueError):
        pass


def _flush_stdout():
    """Flush stdout; if the reader has gone away, discard what is left."""
    try:
        sys.stdout.flush()
    except BrokenPipeError:
        _silence_stdout()


def run():
    """Process entry point: exit codes and clean handling of closed pipes."""
    try:
        code = main()
        sys.stdout.flush()
        return code
    except BrokenPipeError:
        # Output was piped to something that exited early (e.g. `| head`).
        _silence_stdout()
        return 0
    except EOFError:
        print("\nInput closed. Exiting.", file=sys.stderr)
        # input() can swallow a failed prompt flush, leaving text buffered;
        # flush it here so a closed stdout cannot fail again at shutdown.
        _flush_stdout()
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted. Exiting.", file=sys.stderr)
        _flush_stdout()
        return 130


if __name__ == "__main__":
    sys.exit(run())
