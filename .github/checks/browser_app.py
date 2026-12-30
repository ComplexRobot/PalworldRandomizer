# What several files of checks know of the browser app: when it and its .NET run, its window, controls, pages, messages,
# what it keeps in local storage, how to start it again, give a page a history and make the app meet an error, and how
# to tell which element shows or has the focus, what text it holds and whether numbers are near their values.
import json
import re
import time
from enum import Enum, auto
from pathlib import Path

from browsers.start_limits import DOTNET_SECONDS, RELOAD_SECONDS, START_SECONDS
from driver.step_failure import StepFailure

# The seconds to wait for an entry in the error log. The limit only ends a hang.
LOG_SECONDS = 60

# Whether the splash screen is closed.
SPLASH_IS_CLOSED = "document.querySelector('.splash.splash-close') !== null"

# Whether the app runs: the splash screen is closed, and the page shows an enabled button of the app that takes input.
STARTED = (f"{SPLASH_IS_CLOSED} && [...document.querySelectorAll('#app button')]"
    ".some(button => !button.disabled && button.closest('[inert]') === null && button.getClientRects().length > 0)")

# Whether .NET runs. The runtime registers itself once its threads have started.
DOTNET_STARTED = "globalThis.getDotnetRuntime?.(0) !== undefined"

# The state of the page's start: its isolation, its service worker, its reload count and the files it loaded.
PAGE_STATE = """({ isolated: crossOriginIsolated, controlled: navigator.serviceWorker.controller !== null,
    reloads: history.state, ready: document.readyState,
    loaded: performance.getEntriesByType('resource').map(entry => entry.name.split('/').pop()) })"""

# The mark set on the page before a reload, which the reloaded page no longer holds.
RELOAD_MARK = "browserCheckBeforeReload"

# The key in local storage of the error log, which the script of the app names.
ERROR_LOG_SCRIPT = Path("PalworldRandomizer.DomRenderer/Renderer/ErrorLogKey.ts")
ERROR_LOG_KEY = re.search('ErrorLogKey = "(.+)"', ERROR_LOG_SCRIPT.read_text(encoding="utf-8"))[1]

# The error log, or null.
ERROR_LOG = f"localStorage.getItem({json.dumps(ERROR_LOG_KEY)})"

# The text of the error that several cases make the page meet, and one that takes more than one line of a toast.
PAGE_ERROR = "The browser check makes the page meet this error."
LONG_ERROR = "This message of the browser check is long enough to take a second line of the toast. It has the number"

# The function that gives how far the element can scroll down.
SCROLL_ROOM_OF = "(owner => owner.scrollHeight - owner.clientHeight)"

# The function that tells whether the element lies in the window with all its edges.
IS_INSIDE = """(element => {
    const { left, top, right, bottom } = element.getBoundingClientRect();
    return left >= 0 && top >= 0 && right <= innerWidth && bottom <= innerHeight;
})"""

# The plus, the last button of the tab strip.
PLUS = "[...document.querySelectorAll('[role=\"tablist\"] button')].at(-1)"

# The open menu or list of a button, or null, and whether none is open.
MENU = "document.querySelector('[role=\"menu\"]:popover-open')"

# The area of the pages, and the first page in the document that shows, which is that of the selected tab while no tab
# is docked.
SHOWN_PAGE = "[...document.querySelectorAll('.page')].find(page => page.getClientRects().length > 0)"

# Whether that page is the New Tab page, which alone has buttons that open the other pages.
SHOWS_NEW_TAB_PAGE = f"{SHOWN_PAGE}.querySelector('.page-buttons') !== null"

# The state of the tab strip: the place of the control with the keyboard focus among its tabs and buttons, how many tabs
# it holds, the place of the selected tab, and whether the browser shows the focus.
STRIP_STATE = """(() => {
    const controls = [...document.querySelectorAll('[role="tablist"] button')];
    const tabs = controls.filter(control => control.role === 'tab');
    const focused = document.activeElement;
    return [controls.indexOf(focused), tabs.length, tabs.findIndex(tab => tab.ariaSelected === 'true'),
        focused.matches(':focus-visible')];
})()"""

# The stack of the toasts, and the toasts from the oldest to the newest.
ALL_TOASTS = "[...document.querySelectorAll('.toast')]"

# The function that gives the title and the text of the toast, and both of each toast.
TOAST_TEXTS = "(toast => ['.toast-title', '.toast-text'].map(part => toast.querySelector(part).textContent))"
TOASTS = f"{ALL_TOASTS}.map({TOAST_TEXTS})"

# The newest toast, and the X of the oldest one.
NEWEST_TOAST = f"{ALL_TOASTS}.at(-1)"
CLOSE_TOAST = "document.querySelector('.toast .close-toast')"


# How a page loads again.
class Reload(Enum):
    # Its script reloads it.
    BY_SCRIPT = auto()
    # The browser reloads it.
    BY_BROWSER = auto()
    # The browser reloads it without its cache and the service worker, as Control+Shift+R does.
    WITHOUT_CACHE = auto()


# Whether the expression gives True within the seconds. Prints the name of what comes about with the seconds it took.
def comes_in_time(page, name, expression, seconds):
    begun = time.monotonic()
    came = page.waits_for(expression, True, seconds)
    print(f"{name} after {time.monotonic() - begun:.2f} s." if came else f"{name}: not within {seconds} s.")
    return came


# Whether the app of a page that was just opened starts in time.
def starts(page):
    return comes_in_time(page, "The app started", STARTED, START_SECONDS)


# Waits until the app runs, and fails the step with the state of the page when it does not in time.
def wait_for_start(page):
    if not starts(page):
        raise StepFailure("start the app",
            f"usable controls and a closed splash screen within {START_SECONDS} seconds",
            f"the page {page.described(PAGE_STATE)}")


# Whether .NET starts in time on a page whose app runs.
def starts_dotnet(page):
    return comes_in_time(page, ".NET started", DOTNET_STARTED, DOTNET_SECONDS)


# Whether the app runs again in time after the page reloads.
def restarts(page, reload=Reload.BY_SCRIPT):
    page.value(f"globalThis.{RELOAD_MARK} = true")

    if reload is Reload.BY_SCRIPT:
        page.value("setTimeout(() => location.reload())")
    else:
        page.send("Page.reload", {"ignoreCache": reload is Reload.WITHOUT_CACHE})

    return comes_in_time(page, "The app started again", f"globalThis.{RELOAD_MARK} === undefined && {STARTED}",
        RELOAD_SECONDS)


# The expression that makes the page meet an error with the message that no script handled, which Chromium does not log.
def meet_error(message):
    return f"dispatchEvent(new ErrorEvent('error', {{ error: new Error({json.dumps(message)}) }}))"


# Checks under the name that the error log holds the text of the error.
def check_logged(page, results, name, text):
    logged = page.waits_for(f"{ERROR_LOG}?.includes({json.dumps(text)}) ?? false", True, LOG_SECONDS)
    results.check(name, logged, f"the error log holds {json.dumps(page.value(ERROR_LOG))}")
