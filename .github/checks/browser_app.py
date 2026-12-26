# What several files of checks know of the browser app: when it and its .NET run, its window, controls, pages, messages,
# what it keeps in local storage, and how to start it again, give a page a history and make the app meet an error.
import json
import re
import time
from enum import Enum, auto
from pathlib import Path

from browsers.start_limits import DOTNET_SECONDS, RELOAD_SECONDS, START_SECONDS
from driver.step_failure import StepFailure

# The seconds to wait for an entry in the error log. The limit only ends a hang.
LOG_SECONDS = 60

# How far a measured place may lie from the expected one, in CSS pixels.
TOLERANCE = 1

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

# The keys in local storage of the error log, which the script of the app names, and of the settings, whose folder
# starts the key of every settings file.
ERROR_LOG_SCRIPT = Path("PalworldRandomizer.DomRenderer/Renderer/ErrorLogKey.ts")
ERROR_LOG_KEY = re.search('ErrorLogKey = "(.+)"', ERROR_LOG_SCRIPT.read_text(encoding="utf-8"))[1]
SETTINGS_FOLDER = "Palworld-Randomizer/Config/"
SETTINGS_KEY = f"{SETTINGS_FOLDER}Setup.json"

# The error log, or null.
ERROR_LOG = f"localStorage.getItem({json.dumps(ERROR_LOG_KEY)})"

# The text of the error that several cases make the page meet, and one that takes more than one line of a toast.
PAGE_ERROR = "The browser check makes the page meet this error."
LONG_ERROR = "This message of the browser check is long enough to take a second line of the toast. It has the number"

# The element that scrolls as the window, how far it is down and can go, and whether it is at its top or at its end.
APP_WINDOW = "document.querySelector('.window')"
DOWN = f"{APP_WINDOW}.scrollTop"
SCROLL_ROOM = f"(owner => owner.scrollHeight - owner.clientHeight)({APP_WINDOW})"
AT_TOP = f"{DOWN} === 0"
AT_END = f"{DOWN} > 0 && Math.abs({SCROLL_ROOM} - {DOWN}) < {TOLERANCE}"

# Whether the window shows the element whole and below the window buttons, with nothing over its middle.
IN_WINDOW = f"""(element => {{
    const {{ left, top, right, bottom }} = element.getBoundingClientRect();
    const buttons = document.querySelector('.window-buttons')?.getBoundingClientRect().bottom ?? 0;
    return left >= 0 && top >= buttons && bottom <= innerHeight && right <= {APP_WINDOW}.clientWidth
        && element.contains(document.elementFromPoint((left + right) / 2, (top + bottom) / 2));
}})"""

# The plus, the last button of the tab strip.
PLUS = "[...document.querySelectorAll('[role=\"tablist\"] button')].at(-1)"

# The open menu or list of a button, or null.
MENU = "document.querySelector('[role=\"menu\"]:popover-open')"

# The search box of the New Tab page that shows.
SEARCH_BOX = "[...document.querySelectorAll('.search-box')].find(box => box.getClientRects().length > 0)"

# The area of the pages, and the page of the selected tab.
PAGE_AREA = "document.querySelector('.page-area')"
SHOWN_PAGE = "[...document.querySelectorAll('.page')].find(page => page.getClientRects().length > 0)"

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
TOAST_STACK = "document.querySelector('.toast-stack')"
ALL_TOASTS = "[...document.querySelectorAll('.toast')]"

# The title and the text of each toast.
TOASTS = f"""{ALL_TOASTS}.map(toast => ['.toast-title', '.toast-text']
    .map(part => toast.querySelector(part).textContent))"""

# The newest toast, and the X of the oldest one.
NEWEST_TOAST = f"{ALL_TOASTS}.at(-1)"
CLOSE_TOAST = "document.querySelector('.toast .close-toast')"

# Gives the page of the selected tab a history of six entries, of which the fourth is current.
SET_HISTORY = """(() => {
    const area = """ + PAGE_AREA + """;
    let part = area[Object.keys(area).find(key => key.startsWith('__reactFiber$'))];

    while (part.memoizedProps?.Tabs === undefined) {
        part = part.return;
    }

    const tabs = part.memoizedProps.Tabs;
    tabs.ChangeHistory(tabs.State.getState().SelectedId, history => ({
        Behind: [{ Text: 'Third' }, { Text: 'Second' }, history.Current],
        Current: { Text: 'Fourth' },
        Ahead: [{ Text: 'Fifth' }, { Text: 'Sixth' }],
    }));
})()"""

# Takes the rules for web views with position-area from the style sheets, as a web view without it leaves them out, and
# gives how many it took.
LEAVE_OUT_POSITION_AREA = """[...document.styleSheets].map(sheet => {
    const place = [...sheet.cssRules].findIndex(rule => rule.conditionText?.includes('position-area') ?? false);

    if (place >= 0) {
        sheet.deleteRule(place);
    }

    return Number(place >= 0);
}).reduce((sum, count) => sum + count)"""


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


# The button of the New Tab page that shows and has the title.
def page_button(title):
    return (f"[...document.querySelectorAll('.page-button')].find(button => button.getClientRects().length > 0 "
        f"&& button.querySelector('.page-button-title').textContent === {json.dumps(title)})")


# Checks under the name that the error log holds the text of the error.
def check_logged(page, results, name, text):
    logged = page.waits_for(f"{ERROR_LOG}?.includes({json.dumps(text)}) ?? false", True, LOG_SECONDS)
    results.check(name, logged, f"the error log holds {json.dumps(page.value(ERROR_LOG))}")
