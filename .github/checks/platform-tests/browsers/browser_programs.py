import json
from collections.abc import Callable
from pathlib import Path

from browsers.browser_program import BrowserProgram
from cases.browser import Browser

# The features of Chrome that it runs without. TcpPortRandomizationWin asks Windows for a random port for each
# connection. Windows then refuses about one connection in 16,384 with error 10055, when it picks port 65535, and Chrome
# 159 does not try again: https://chromium.googlesource.com/chromium/src/+/4282d704504f75375d1947ad7c0d79ab7ebd41be
CHROME_FEATURES_OFF = ("Translate", "TcpPortRandomizationWin")

# The arguments of Chrome beside its profile. Chrome reads only the last --disable-features. The last argument makes it
# write CHROME_LOG in the profile.
CHROME_ARGUMENTS = ("--no-first-run", "--no-default-browser-check", "--disable-search-engine-choice-screen",
    f"--disable-features={','.join(CHROME_FEATURES_OFF)}", "--enable-logging")
CHROME_LOG = "chrome_debug.log"

# The preferences of Firefox that make its new windows and tabs blank and turn off its welcome pages, its terms and
# privacy notices, its question about the default browser, its translations, the experiments that change it from one
# start to the next and, through the message providers, its offers, such as the one to pin it to the taskbar.
FIREFOX_PREFERENCES: dict[str, bool | int | str] = {
    "app.shield.optoutstudies.enabled": False,
    "browser.aboutwelcome.enabled": False,
    "browser.newtab.preload": False,
    "browser.newtabpage.activity-stream.asrouter.providers.cfr": "null",
    "browser.newtabpage.activity-stream.asrouter.providers.message-groups": "null",
    "browser.newtabpage.activity-stream.asrouter.providers.messaging-experiments": "null",
    "browser.newtabpage.activity-stream.asrouter.providers.onboarding": "null",
    "browser.newtabpage.enabled": False,
    "browser.preonboarding.enabled": False,
    "browser.shell.checkDefaultBrowser": False,
    "browser.startup.homepage_override.mstone": "ignore",
    "browser.startup.page": 0,
    "browser.translations.enable": False,
    "datareporting.policy.dataSubmissionPolicyBypassNotification": True,
    "nimbus.rollouts.enabled": False,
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
