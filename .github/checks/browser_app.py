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

# How far a measured place may lie from the expected one, in CSS pixels.
TOLERANCE = 1

# The seconds after which a step that has to change nothing would have changed something.
SETTLE_SECONDS = 0.5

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

# The function that gives how far the element can scroll down, and those that tell whether it is at its top and whether
# it is below its top and at its end.
SCROLL_ROOM_OF = "(owner => owner.scrollHeight - owner.clientHeight)"
IS_AT_TOP = "(owner => owner.scrollTop === 0)"
IS_AT_END = f"""(owner => owner.scrollTop > 0
    && Math.abs({SCROLL_ROOM_OF}(owner) - owner.scrollTop) < {TOLERANCE})"""

# The element that scrolls as the window, how far it is down and can go, and whether it is at its top or at its end.
APP_WINDOW = "document.querySelector('.window')"
DOWN = f"{APP_WINDOW}.scrollTop"
SCROLL_ROOM = f"{SCROLL_ROOM_OF}({APP_WINDOW})"
AT_TOP = f"{IS_AT_TOP}({APP_WINDOW})"
AT_END = f"{IS_AT_END}({APP_WINDOW})"

# Whether the window shows the element whole and below the window buttons, with nothing over its middle.
IN_WINDOW = f"""(element => {{
    const {{ left, top, right, bottom }} = element.getBoundingClientRect();
    const buttons = document.querySelector('.window-buttons')?.getBoundingClientRect().bottom ?? 0;
    return left >= 0 && top >= buttons && bottom <= innerHeight && right <= {APP_WINDOW}.clientWidth
        && element.contains(document.elementFromPoint((left + right) / 2, (top + bottom) / 2));
}})"""

# The function that tells whether the element lies in the window with all its edges.
IS_INSIDE = """(element => {
    const { left, top, right, bottom } = element.getBoundingClientRect();
    return left >= 0 && top >= 0 && right <= innerWidth && bottom <= innerHeight;
})"""

# The function that tells whether the element shows. A hidden panel keeps its size and is invisible.
IS_VISIBLE = "(element => element.checkVisibility({ visibilityProperty: true }))"

# The function that gives the text nodes in the element in the order of the document.
TEXTS_OF = """(element => {
    const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
    const texts = [];

    while (walker.nextNode()) {
        texts.push(walker.currentNode);
    }

    return texts;
})"""

# The function that gives the size of the text of the element in CSS pixels.
FONT_SIZE_OF = "(element => Number.parseFloat(getComputedStyle(element).fontSize))"

# The end of a selector that leaves out what lies in a hidden part. The categories that the user opened stay in the
# document, all but one of them hidden.
NOT_IN_HIDDEN = ":not([hidden] *)"

# The style of the ring that the app draws around the element with the focus.
APP_RING = "solid"

# The function that notes how far each of the parts is scrolled down, and returns the one that scrolls them back there.
NOTE_SCROLL_PLACES = """(parts => {
    const places = parts.map(part => [part, part.scrollTop]);
    return () => places.forEach(([part, top]) => {
        part.scrollTop = top;
    });
})"""

# The plus, the last button of the tab strip.
PLUS = "[...document.querySelectorAll('[role=\"tablist\"] button')].at(-1)"

# The open menu or list of a button, or null, and whether none is open.
MENU = "document.querySelector('[role=\"menu\"]:popover-open')"
NO_MENU = f"{MENU} === null"

# The first search box that shows, which is that of the New Tab page wherever this page shows alone.
SEARCH_BOX = "[...document.querySelectorAll('.search-box')].find(box => box.getClientRects().length > 0)"

# The area of the pages, and the first page in the document that shows, which is that of the selected tab while no tab
# is docked.
PAGE_AREA = "document.querySelector('.page-area')"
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
TOAST_STACK = "document.querySelector('.toast-stack')"
ALL_TOASTS = "[...document.querySelectorAll('.toast')]"

# The function that gives the title and the text of the toast, and both of each toast.
TOAST_TEXTS = "(toast => ['.toast-title', '.toast-text'].map(part => toast.querySelector(part).textContent))"
TOASTS = f"{ALL_TOASTS}.map({TOAST_TEXTS})"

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


# Waits until the app runs, and makes its page act as if it had the focus of the system.
def start_with_focus(page):
    wait_for_start(page)
    page.emulate_focus()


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


# Whether the element that the expression gives has the focus.
def is_focused(element):
    return f"document.activeElement === {element}"


# Whether the element that the expression gives has the focus, and the style of the ring around it.
def focus_and_ring(element):
    return f"[{is_focused(element)}, getComputedStyle({element}).outlineStyle]"


# The expression that tells whether each number of the list is the one at its place in the values, within the tolerance.
def all_near(numbers, values):
    return f"({numbers}).every((number, place) => Math.abs(number - {list(values)}[place]) <= {TOLERANCE})"


# Checks under the name that the numbers of the list get the values, within the tolerance.
def check_near(page, results, name, numbers, values):
    reached = page.waits_for(all_near(numbers, values), True)
    results.check(name, reached, f"the page gives {page.value(numbers)}, expected {list(values)}")


# Closes the open menu with Escape.
def close_menu(page):
    page.press_key("Escape")
    page.wait_for(NO_MENU, True)


# Takes the rules for web views with position-area from the style sheets, and checks under the name that they held one.
def leave_out_position_area(page, results, name):
    taken = page.value(LEAVE_OUT_POSITION_AREA)
    results.check(name, taken == 1, f"the style sheets held {taken} such rules")


# Checks under the name that the error log holds the text of the error.
def check_logged(page, results, name, text):
    logged = page.waits_for(f"{ERROR_LOG}?.includes({json.dumps(text)}) ?? false", True, LOG_SECONDS)
    results.check(name, logged, f"the error log holds {json.dumps(page.value(ERROR_LOG))}")
