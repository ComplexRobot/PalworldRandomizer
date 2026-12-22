from cases.browser import Browser
from cases.operating_system import OperatingSystem
from cases.target_profile import TargetProfile

WINDOWS_DESKTOP = TargetProfile("Windows desktop", OperatingSystem.WINDOWS, None)
MAC_DESKTOP = TargetProfile("macOS desktop", OperatingSystem.MACOS, None)
LINUX_DESKTOP = TargetProfile("Linux desktop", OperatingSystem.LINUX, None)
CHROME_ON_WINDOWS = TargetProfile("Chrome on Windows", OperatingSystem.WINDOWS, Browser.CHROME, "159.0")
CHROME_ON_MAC = TargetProfile("Chrome on macOS", OperatingSystem.MACOS, Browser.CHROME, "159.0")
CHROME_ON_LINUX = TargetProfile("Chrome on Linux", OperatingSystem.LINUX, Browser.CHROME, "159.0")
FIREFOX_ON_WINDOWS = TargetProfile("Firefox on Windows", OperatingSystem.WINDOWS, Browser.FIREFOX, "162.0")
FIREFOX_ON_MAC = TargetProfile("Firefox on macOS", OperatingSystem.MACOS, Browser.FIREFOX, "162.0")
FIREFOX_ON_LINUX = TargetProfile("Firefox on Linux", OperatingSystem.LINUX, Browser.FIREFOX, "162.0")
SAFARI_ON_MAC = TargetProfile("Safari on macOS", OperatingSystem.MACOS, Browser.SAFARI, "27.2")

# A profile of the desktop app and of each browser on each system it runs on, which the tests of the cases run on.
PROFILES = (WINDOWS_DESKTOP, MAC_DESKTOP, LINUX_DESKTOP, CHROME_ON_WINDOWS, CHROME_ON_MAC, CHROME_ON_LINUX,
    FIREFOX_ON_WINDOWS, FIREFOX_ON_MAC, FIREFOX_ON_LINUX, SAFARI_ON_MAC)
