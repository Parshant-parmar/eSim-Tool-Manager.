import re


def extract_version_number(version_text):
    if not version_text:
        return None

    match = re.search(r"\d+\.\d+(\.\d+)?", version_text)
    if match:
        return match.group()

    match = re.search(r"\d+", version_text)
    if match:
        return match.group()

    return None


def is_valid_version_string(version_string):
    """True only for dotted decimal versions such as '34', '6.0', '7.0.10'."""
    if not isinstance(version_string, str):
        return False
    return re.fullmatch(r"\d+(\.\d+)*", version_string) is not None


def version_to_tuple(version_string):
    parts = version_string.split(".")
    numbers = []
    for part in parts:
        numbers.append(int(part))
    return tuple(numbers)


def is_version_compatible(installed_version_text, min_version):
    version_number = extract_version_number(installed_version_text)

    if version_number is None:
        return False, "Could not detect installed version."

    # A malformed configured minimum must produce a clear message, not a
    # ValueError traceback.
    if not is_valid_version_string(min_version):
        return False, f"Configured minimum version {min_version!r} is not a valid version number."

    installed_tuple = version_to_tuple(version_number)
    min_tuple = version_to_tuple(min_version)

    length = max(len(installed_tuple), len(min_tuple))
    installed_padded = installed_tuple + (0,) * (length - len(installed_tuple))
    min_padded = min_tuple + (0,) * (length - len(min_tuple))

    if installed_padded >= min_padded:
        return True, f"Installed version {version_number} meets the minimum required version {min_version}."
    else:
        return False, f"Installed version {version_number} is below the minimum required version {min_version}."
