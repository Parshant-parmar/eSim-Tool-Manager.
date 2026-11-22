import os
import platform
import subprocess

from tools import is_valid_package_name


def running_as_root():
    geteuid = getattr(os, "geteuid", None)
    return geteuid is not None and geteuid() == 0


def install_tool(tool):
    current_os = platform.system()

    if current_os != "Linux":
        print("Automatic installation is not supported on this operating system.")
        print(f"Please install {tool['name']} manually from its official website.")
        return False

    package_name = tool["apt_package"]

    # Refuse anything that apt-get could interpret as an option or a
    # different kind of target (e.g. "-oAPT::Foo=bar", "pkg=1.0", "../x.deb").
    if not is_valid_package_name(package_name):
        print(f"Refusing to install: {package_name!r} is not a valid package name.")
        return False

    # Only use sudo when it is actually needed. Root has no use for it and
    # minimal root containers often do not ship it.
    command = ["apt-get", "install", "-y", package_name]
    if not running_as_root():
        command = ["sudo"] + command

    print("The following command will be run to install the tool:")
    print(" ".join(command))

    try:
        result = subprocess.run(command, check=False)
        if result.returncode == 0:
            return True
        else:
            print(f"Installation command failed with exit code {result.returncode}.")
            return False
    except KeyboardInterrupt:
        print("Installation interrupted.")
        return False
    except Exception as error:
        print(f"Installation failed: {error}")
        return False
