import os
import subprocess
import winreg
from pathlib import Path

from cases.browser import Browser
from driver.driver_error import DriverError

# The registry key under which the installer of an app names the app's executable.
APP_PATHS = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"
EXECUTABLE_NAMES = {Browser.CHROME: "chrome.exe", Browser.FIREFOX: "firefox.exe"}

# The variable that hands the path of the executable to PowerShell, and the command that prints the file's version.
EXECUTABLE_VARIABLE = "BROWSER_EXECUTABLE"
PRINT_VERSION = f"(Get-Item -LiteralPath $env:{EXECUTABLE_VARIABLE}).VersionInfo.ProductVersion"
VERSION_LIMIT_SECONDS = 60


# The executable of the browser that is installed on this system, as its installer registered it. Fails when none is.
def installed_executable(browser: Browser) -> Path:
    try:
        path = winreg.QueryValue(winreg.HKEY_LOCAL_MACHINE, rf"{APP_PATHS}\{EXECUTABLE_NAMES[browser]}")
    except OSError as error:
        raise DriverError(f"{browser.value} is not installed: {error}") from error

    return Path(path.strip('"'))


# The version that the executable itself names, such as "159.0.7812.60". Fails when it names none.
def version_of(executable: Path) -> str:
    try:
        version = subprocess.run(["powershell", "-NoProfile", "-Command", PRINT_VERSION], capture_output=True,
            check=True, env={**os.environ, EXECUTABLE_VARIABLE: str(executable)}, text=True,
            timeout=VERSION_LIMIT_SECONDS).stdout.strip()
    except (OSError, subprocess.SubprocessError) as error:
        raise DriverError(f"the version of {executable} could not be read: {error}") from error

    if not version:
        raise DriverError(f"{executable} names no version")

    return version
