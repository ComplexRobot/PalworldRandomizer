import json
from collections.abc import Callable
from pathlib import Path

from browsers.browser_program import BrowserProgram
from cases.browser import Browser

# The arguments of Chrome beside its profile. The last one makes it write CHROME_LOG in the profile.
CHROME_ARGUMENTS = ("--no-first-run", "--no-default-browser-check", "--disable-search-engine-choice-screen",
    "--disable-features=Translate", "--enable-logging")
CHROME_LOG = "chrome_debug.log"

# The preferences of Firefox that turn off its welcome pages, its terms and privacy notices, its question about the
# default browser and its translations.
FIREFOX_PREFERENCES: dict[str, bool | str] = {
    "browser.aboutwelcome.enabled": False,
    "browser.preonboarding.enabled": False,
    "browser.shell.checkDefaultBrowser": False,
    "browser.startup.homepage_override.mstone": "ignore",
    "browser.translations.enable": False,
    "datareporting.policy.dataSubmissionPolicyBypassNotification": True,
    "startup.homepage_welcome_url": "about:blank",
    "startup.homepage_welcome_url.additional": "",
    "termsofuse.bypassNotification": True,
}

# The file of a profile that Firefox reads its preferences from at each start.
FIREFOX_PREFERENCES_FILE = "user.js"


# Chrome at the path of its executable.
def chrome(executable: Path) -> BrowserProgram:
    return BrowserProgram(executable, lambda profile: (f"--user-data-dir={profile}", *CHROME_ARGUMENTS), {},
        (CHROME_LOG,))


# Firefox at the path of its executable. On Windows that executable starts the browser as another process, and
# -wait-for-browser keeps the first process running until the browser ends.
def firefox(executable: Path) -> BrowserProgram:
    preferences = "".join(f"user_pref({json.dumps(name)}, {json.dumps(value)});\n"
        for name, value in FIREFOX_PREFERENCES.items())
    return BrowserProgram(executable, lambda profile: ("-wait-for-browser", "-profile", str(profile)),
        {FIREFOX_PREFERENCES_FILE: preferences}, ())


# The function that gives the program of each browser at the path of its executable.
BROWSER_PROGRAMS: dict[Browser, Callable[[Path], BrowserProgram]] = {
    Browser.CHROME: chrome,
    Browser.FIREFOX: firefox,
}
