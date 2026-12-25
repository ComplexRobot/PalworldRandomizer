# What the checks of several files know of the browser app: when it runs, its controls and messages, what it keeps in
# local storage, and how to start it again and make it meet an error.
import json
import re
from pathlib import Path

from driver.step_failure import StepFailure

# The seconds to wait for the app to start.
START_SECONDS = 60

# Whether the splash screen is closed.
SPLASH_IS_CLOSED = "document.querySelector('.splash.splash-close') !== null"

# Whether the app runs: the splash screen is closed, and the page shows an enabled button of the app that takes input.
STARTED = (f"{SPLASH_IS_CLOSED} && [...document.querySelectorAll('#app button')]"
    ".some(button => !button.disabled && button.closest('[inert]') === null && button.getClientRects().length > 0)")

# The state of the page's start: its isolation, its service worker, its reload count and the files it loaded.
PAGE_STATE = """({ isolated: crossOriginIsolated, controlled: navigator.serviceWorker.controller !== null,
    reloads: history.state, ready: document.readyState,
    loaded: performance.getEntriesByType('resource').map(entry => entry.name.split('/').pop()) })"""

# The mark set on the page before a reload, which the reloaded page no longer holds.
RELOAD_MARK = "browserCheckBeforeReload"

# The keys in local storage of the error log, which the script of the app names, and of the settings, whose folder
# starts the key of every settings file.
ERROR_LOG_SCRIPT = Path("PalworldRandomizer.DomRenderer/Renderer/ErrorLogKey.ts")
ERROR_LOG_KEY = re.search('ErrorLogKey = "(.+)"', ERROR_LOG_SCRIPT.read_text(encoding="utf-8"))[1]
SETTINGS_FOLDER = "Palworld-Randomizer/Config/"
SETTINGS_KEY = f"{SETTINGS_FOLDER}Setup.json"

# The error log, or null.
ERROR_LOG = f"localStorage.getItem({json.dumps(ERROR_LOG_KEY)})"

# The text of the error that several cases make the page meet.
PAGE_ERROR = "The browser check makes the page meet this error."

# The plus, the last button of the tab strip.
PLUS = "[...document.querySelectorAll('[role=\"tablist\"] button')].at(-1)"

# The search box of the New Tab page that shows.
SEARCH_BOX = "[...document.querySelectorAll('.search-box')].find(box => box.getClientRects().length > 0)"

# The state of the tab strip: the place of the control with the keyboard focus among its tabs and buttons, how many tabs
# it holds, the place of the selected tab, and whether the browser shows the focus.
STRIP_STATE = """(() => {
    const controls = [...document.querySelectorAll('[role="tablist"] button')];
    const tabs = controls.filter(control => control.role === 'tab');
    const focused = document.activeElement;
    return [controls.indexOf(focused), tabs.length, tabs.findIndex(tab => tab.ariaSelected === 'true'),
        focused.matches(':focus-visible')];
})()"""

# The title and the text of each toast.
TOASTS = """[...document.querySelectorAll('.toast')].map(toast => ['.toast-title', '.toast-text']
    .map(part => toast.querySelector(part).textContent))"""


# Waits until the app runs, and fails the step with the state of the page when it does not in time.
def wait_for_start(page):
    if not page.waits_for(STARTED, True, START_SECONDS):
        raise StepFailure("start the app",
            f"usable controls and a closed splash screen within {START_SECONDS} seconds",
            f"the page {page.described(PAGE_STATE)}")


# Whether the app runs again after the page reloads. Its script reloads it, or, when without_cache is given, the browser
# does, without its cache and the service worker when that is True.
def restarts(page, without_cache=None):
    page.value(f"globalThis.{RELOAD_MARK} = true")

    if without_cache is None:
        page.value("setTimeout(() => location.reload())")
    else:
        page.send("Page.reload", {"ignoreCache": without_cache})

    return page.waits_for(f"globalThis.{RELOAD_MARK} === undefined && {STARTED}", True, START_SECONDS)


# The expression that makes the page meet an error with the message that no script handled, which Chromium does not log.
def meet_error(message):
    return f"dispatchEvent(new ErrorEvent('error', {{ error: new Error({json.dumps(message)}) }}))"


# Checks under the name that the error log holds the text of the error.
def check_logged(page, results, name, text):
    logged = page.waits_for(f"{ERROR_LOG}?.includes({json.dumps(text)}) ?? false", True, START_SECONDS)
    results.check(name, logged, f"the error log holds {json.dumps(page.value(ERROR_LOG))}")
