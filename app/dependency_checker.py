import platform
import shutil

from installer import running_as_root


def check_dependencies(tool):
    
    system_issues = []
    tool_issues = []

    current_os = platform.system()

    if current_os != "Linux":
        system_issues.append(
            "Automatic installation is currently supported on Linux systems using apt/apt-get."
        )
        system_issues.append(f"Detected OS: {current_os}")
        return system_issues, tool_issues

    if shutil.which("apt-get") is None:
        system_issues.append(
            "apt-get was not found. This tool requires a Debian/Ubuntu based Linux system."
        )

    if not running_as_root() and shutil.which("sudo") is None:
        system_issues.append(
            "sudo was not found. Installing packages requires sudo privileges."
        )

    for dependency in tool.get("dependencies", []):
        if shutil.which(dependency) is None:
            tool_issues.append(f"Required dependency not found: {dependency}")

    return system_issues, tool_issues
