import os
import winreg
from pathlib import Path

from browsers.printed_version import printed_version
from cases.browser import Browser
from driver.driver_error import DriverError
from windows.powershell import POWERSHELL

# The registry key under which the installer of an app names the app's executable.
APP_PATHS = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"
EXECUTABLE_NAMES = {Browser.CHROME: "chrome.exe", Browser.FIREFOX: "firefox.exe"}

# The variable that hands the path of the executable to PowerShell, and the command that prints the file's version.
EXECUTABLE_VARIABLE = "BROWSER_EXECUTABLE"
PRINT_VERSION = f"(Get-Item -LiteralPath $env:{EXECUTABLE_VARIABLE}).VersionInfo.ProductVersion"


# The executable of the browser that is installed on this system, as its installer registered it. Fails when none is.
def installed_executable(browser: Browser) -> Path:
    try:
        path = winreg.QueryValue(winreg.HKEY_LOCAL_MACHINE, rf"{APP_PATHS}\{EXECUTABLE_NAMES[browser]}")
    except OSError as error:
        raise DriverError(f"{browser.value} is not installed: {error}") from error

    return Path(path.strip('"'))


# The version that the executable itself names, such as "159.0.7812.60". Fails when it names none.
def version_of(executable: Path) -> str:
    return printed_version(executable, [*POWERSHELL, PRINT_VERSION],
        {**os.environ, EXECUTABLE_VARIABLE: str(executable)})
