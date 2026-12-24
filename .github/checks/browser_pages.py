# The checks of the New Tab page, the title of the window, the page of the selected tab, the toasts, the status bar, the
# symbols of the strip, the licenses of the Settings page, the focus and the scroll position of each page and a page
# that fails in a real browser, for browser_subpath.py. They run on a started page with one tab whose title CHANGE_TITLE
# changed before the start, click and type with the real mouse and keyboard of the browser and read what it draws.
import json
import time

from browser_strip import middle_of, move, point_in, press, release
from driver.rectangle import Rectangle

# The seconds to wait for the page to show a state, and between two looks.
STATE_SECONDS = 10
POLL_SECONDS = 0.25

# The titles of the New Tab page and of the pages that it offers, in their order, and a search with the page it finds.
NEW_TAB = "New Tab"
PAGES = ["Pal Spawn Randomizer Settings", "Pal Spawn Randomizer Generate", "Pal Spawn Editor", "Settings"]
SEARCH = "edit"
FOUND_PAGE = "Pal Spawn Editor"
UNKNOWN_SEARCH = "no such page"

# The title of the window, and a script that gives each document another one before the app starts, so that only the app
# can bring the title of the window back.
WINDOW_TITLE = "Palworld Randomizer"
CHANGE_TITLE = """new MutationObserver((_, observer) => {
    if (document.title !== '') {
        observer.disconnect();
        document.title = 'Title before the start';
    }
}).observe(document, { childList: true, subtree: true });"""

# The title of the toast of an error, and the messages of the errors that the checks make the page meet.
ERROR_TITLE = "Something went wrong"
FIRST_ERROR = "The first error of the browser check."
SECOND_ERROR = "The second error of the browser check."

# The elements that the checks click.
SEARCH_BOX = "[...document.querySelectorAll('.search-box')].find(box => box.getClientRects().length > 0)"
PAGE_BUTTON = "[...document.querySelectorAll('.page-button')].find(button => button.getClientRects().length > 0)"
PLUS = "document.querySelector('[role=\"tablist\"]').lastElementChild"
FIRST_TAB = "document.querySelector('[role=\"tab\"]')"
LAST_TAB = "[...document.querySelectorAll('[role=\"tab\"]')].at(-1)"
FIRST_CLOSE = "document.querySelector('.toast .close-toast')"

# The section with the licenses on the Settings page: its name, which opens it, whether the page asked for the file with
# the licenses so far, and whether the open section shows a text that names a package of the UI and can scroll.
LICENSES = "document.querySelector('.licenses > summary')"
ASKED_FOR_LICENSES = """performance.getEntriesByType('resource')
    .some(entry => entry.name.endsWith('/Assets/Notices.txt'))"""
SHOWS_LICENSES = """(() => {
    const box = document.querySelector('.licenses[open] > .licenses-text');
    return box !== null && /^react-dom [0-9.]+ [(]MIT[)]$/m.test(box.value) && box.scrollHeight > box.clientHeight;
})()"""

# The character of the symbol of each page, by its title, and the family name in the file of the symbol font.
SYMBOLS = {NEW_TAB: "\uF462", "Pal Spawn Randomizer Settings": "\uF587", "Pal Spawn Randomizer Generate": "\uEF36",
    "Pal Spawn Editor": "\uF2EF", "Settings": "\uF6A9"}
SYMBOL_FONT = "FluentSystemIcons-Regular"

# The symbols of the strip and of the buttons at its end, without those of the closed language list.
STRIP_SYMBOLS = ".tab-strip .symbol, .strip-end button > .symbol"

# The title of each tab, the character of its symbol and whether the symbol has a width.
TAB_LOOKS = """[...document.querySelectorAll('[role="tab"]')].map(tab => {
    const symbol = tab.querySelector('.symbol');
    return [tab.querySelector('.tab-title').textContent, symbol.textContent, symbol.getBoundingClientRect().width > 0];
})"""

# Whether the status bar has a height, ends at the bottom edge of the window and lies below the page, and its text.
STATUS_BAR = """(() => {
    const [bar, page] = ['.status-bar', '.page-area'].map(selector => document.querySelector(selector));
    const [place, above] = [bar, page].map(part => part.getBoundingClientRect());
    return [place.height > 0, place.bottom === innerHeight, place.top >= above.bottom, bar.textContent];
})()"""

# What the page draws: the title of the window, the titles of the tabs and the place of the selected one, whether the
# page area lies below the strip, the title of the tab that names it and the text that it shows, the titles of the page
# buttons and how many have their description below the title, whether the text for a search without a match shows, how
# many history buttons show, and the title and the text of each toast with how many of them lie over the page. Leaves
# out what the pages of other tabs hold.
STATE = """(() => {
    const shown = selector => [...document.querySelectorAll(selector)].filter(part => part.getClientRects().length > 0);
    const textsOf = selector => shown(selector).map(part => part.textContent);
    const areaOf = part => part.getBoundingClientRect();
    const isBelow = (lower, upper) => areaOf(lower).height > 0 && areaOf(upper).height > 0
        && areaOf(lower).top >= areaOf(upper).bottom;
    const [strip] = shown('.tab-strip');
    const [pageArea] = shown('.page-area');
    const page = areaOf(pageArea);
    const [panel] = shown('.page');
    return {
        window_title: document.title,
        tabs: textsOf('[role="tab"] .tab-title'),
        selected: shown('[role="tab"]').findIndex(tab => tab.ariaSelected === 'true'),
        page_below_strip: isBelow(pageArea, strip),
        page_name: document.getElementById(panel.getAttribute('aria-labelledby'))
            ?.querySelector('.tab-title').textContent ?? null,
        page_text: pageArea.innerText.trim(),
        pages: textsOf('.page-button-title'),
        described: shown('.page-button').filter(button => isBelow(button.querySelector('.page-button-description'),
            button.querySelector('.page-button-title'))).length,
        no_match: shown('.no-matching-pages').some(text => areaOf(text).height > 0),
        history_buttons: shown('.history-buttons button').length,
        toasts: shown('.toast').map(toast => ['.toast-title', '.toast-text']
            .map(part => toast.querySelector(part).textContent)),
        toasts_over_page: shown('.toast').map(areaOf).filter(toast => toast.left >= page.left
            && toast.right <= page.right && toast.top >= page.top && toast.bottom <= page.bottom).length,
    };
})()"""

# The page of the selected tab, and its place: the pixels by which it is scrolled down, and the name of the tag of its
# element with the focus, which is div for the page itself, or null while the focus is elsewhere.
SHOWN_PAGE = "[...document.querySelectorAll('.page')].find(page => page.getClientRects().length > 0)"
PLACE = f"""(page => [page.scrollTop, page.contains(document.activeElement) ? document.activeElement.localName
    : null])({SHOWN_PAGE})"""

# The height of the window at which the Settings page with its open licenses does not fit, and the pixels by which the
# check scrolls that page down.
LOW_PAGE = 400
SCROLLED = 40

# The flags of the Control key and the Shift key in the key events of DevTools.
CONTROL = 2
SHIFT = 8

# The left, the top, the width and the height of each of the last two tabs.
LAST_TABS = """[...document.querySelectorAll('[role="tab"]')].slice(-2).map(tab => {
    const { left, top, width, height } = tab.getBoundingClientRect();
    return [left, top, width, height];
})"""

# The size of the text in the search box in pixels, and the smallest one at which Safari on an iPhone does not zoom in.
SEARCH_TEXT_SIZE = f"Number.parseFloat(getComputedStyle({SEARCH_BOX}).fontSize)"
UNZOOMED_TEXT_SIZE = 16

# Makes the search for FAILING_SEARCH throw an error while the page is drawn, and ends that.
FAILING_SEARCH = "fail"
DRAWING_ERROR = "The browser check makes the page fail."
FAIL_SEARCH = f"""(() => {{
    const trim = String.prototype.trim;
    globalThis.browserCheckTrim = trim;
    String.prototype.trim = function () {{
        if (String(this) === {json.dumps(FAILING_SEARCH)}) {{
            throw new Error({json.dumps(DRAWING_ERROR)});
        }}

        return trim.call(this);
    }};
}})()"""
END_FAILURE = "String.prototype.trim = globalThis.browserCheckTrim"

# The heading of the message in place of a page that failed, and whether the error log holds the error with its stack.
FAILURE_HEADING = f"{SHOWN_PAGE}.querySelector('[role=\"alert\"] h2')?.textContent ?? null"
ERROR_LOGGED = f"""Object.values(localStorage).some(text => text.includes({json.dumps(DRAWING_ERROR)})
    && text.slice(text.indexOf({json.dumps(DRAWING_ERROR)})).split('\\n')[1]?.trim().startsWith('at '))"""


# The button of the New Tab page that shows and has the title.
def page_button(title):
    return (f"[...document.querySelectorAll('.page-button')].find(button => button.getClientRects().length > 0 "
        f"&& button.querySelector('.page-button-title').textContent === {json.dumps(title)})")


# Makes the page meet an error with the message that no script handled, which Chromium does not log.
def meet_error(message):
    return f"dispatchEvent(new ErrorEvent('error', {{ error: new Error({json.dumps(message)}) }}))"


# Checks under the name that the page shows each value of the expected ones, by their names in STATE, in time.
def check_state(page, results, name, **expected):
    deadline = time.monotonic() + STATE_SECONDS

    while True:
        state = page.value(STATE)
        passed = all(state[key] == value for key, value in expected.items())

        if passed or time.monotonic() >= deadline:
            break

        time.sleep(POLL_SECONDS)

    results.check(name, passed, f"the page shows {json.dumps(state)}, expected {json.dumps(expected)}")


# Checks the New Tab page: its buttons, a search that finds a page, one that finds none and an empty one.
def check_new_tab_page(page, results):
    check_state(page, results, "Page buttons with the description below the title", tabs=[NEW_TAB], pages=PAGES,
        described=len(PAGES), no_match=False, history_buttons=0)
    check_state(page, results, "Window title from the app", window_title=WINDOW_TITLE, pages=PAGES)
    page.save_screenshot("New-Tab-page")
    page.click_element(SEARCH_BOX, STATE_SECONDS)
    page.send("Input.insertText", {"text": UNKNOWN_SEARCH})
    check_state(page, results, "Search that no page matches", pages=[], no_match=True)
    page.value(f"{SEARCH_BOX}.select()")
    page.send("Input.insertText", {"text": SEARCH})
    check_state(page, results, "Search that finds a page", pages=[FOUND_PAGE], no_match=False)


# Checks that a click on the button of the found page, which is empty, opens the page in the same tab, and that the page
# below the strip is that of the selected tab.
def check_opened_page(page, results):
    page.click_element(PAGE_BUTTON, STATE_SECONDS)
    check_state(page, results, "Page opened in the same tab", tabs=[FOUND_PAGE], selected=0,
        page_name=FOUND_PAGE, page_text="", pages=[], history_buttons=0)
    check_state(page, results, "Window title with an opened page", window_title=WINDOW_TITLE, page_name=FOUND_PAGE)
    page.click_element(PLUS, STATE_SECONDS)
    check_state(page, results, "Page of a new tab", tabs=[FOUND_PAGE, NEW_TAB], selected=1, page_name=NEW_TAB,
        pages=PAGES, page_below_strip=True)
    page.click_element(FIRST_TAB, STATE_SECONDS)
    check_state(page, results, "Page of the clicked tab", tabs=[FOUND_PAGE, NEW_TAB], selected=0,
        page_name=FOUND_PAGE, page_text="", pages=[], page_below_strip=True)


# Checks that each error of the page shows a toast over the page, and that the X of the first one closes it alone.
def check_toasts(page, results):
    page.value(meet_error(FIRST_ERROR))
    page.value(meet_error(SECOND_ERROR))
    check_state(page, results, "Toasts over the page",
        toasts=[[ERROR_TITLE, FIRST_ERROR], [ERROR_TITLE, SECOND_ERROR]], toasts_over_page=2)
    page.save_screenshot("Toasts")
    page.click_element(FIRST_CLOSE, STATE_SECONDS)
    check_state(page, results, "Toast closed by its X", toasts=[[ERROR_TITLE, SECOND_ERROR]], toasts_over_page=1)


# Checks the status bar.
def check_status_bar(page, results):
    status_bar = page.value(STATUS_BAR)
    results.check("Status bar without text at the bottom edge", status_bar == [True, True, True, ""],
        f"height above 0, at the bottom edge, below the page, text: {status_bar}")


# Opens the pages that no tab shows yet, each in a new tab, and checks the symbol of each tab and that the browser draws
# every symbol of the strip in the symbol font of the app. The strip holds a tab with FOUND_PAGE and a new tab.
def check_symbols(page, results):
    others = [title for title in PAGES if title != FOUND_PAGE]

    for title in others:
        page.click_element(PLUS, STATE_SECONDS)
        page.click_element(page_button(title), STATE_SECONDS)

    looks = [[title, SYMBOLS[title], True] for title in (FOUND_PAGE, NEW_TAB, *others)]
    shown = page.waits_for(TAB_LOOKS, looks, STATE_SECONDS)
    results.check("Symbol of the page on each tab", shown, f"the tabs show {page.value(TAB_LOOKS)}, expected {looks}")
    fonts = symbol_fonts(page)
    results.check("Symbols in the symbol font", len(fonts) > len(looks)
        and all(font == [(SYMBOL_FONT, True)] for font in fonts),
        f"the family and whether the page brings the font, for each symbol: {fonts}")


# Checks that the page loads the licenses only when the user opens their section on the Settings page, the page of the
# selected tab. The browser may list a request only after the page has its answer.
def check_licenses(page, results):
    early = page.value(ASKED_FOR_LICENSES)
    results.check("Licenses not loaded before the user opens them", early is False,
        f"the page asked for Assets/Notices.txt already: {early}")
    page.click_element(LICENSES, STATE_SECONDS)
    shown = page.waits_for(SHOWS_LICENSES, True, STATE_SECONDS)
    asked = page.waits_for(ASKED_FOR_LICENSES, True, STATE_SECONDS)
    results.check("Licenses in the open section", shown and asked,
        f"the section shows the licenses as a text that scrolls: {shown}, the page asked for them: {asked}")
    page.save_screenshot("Licenses")


# Checks that the selected page is at the place that PLACE gives.
def check_place(page, results, name, place):
    reached = page.waits_for(f"JSON.stringify({PLACE})", json.dumps(place, separators=(",", ":")), STATE_SECONDS)
    results.check(name, reached, f"the page is at {page.value(PLACE)}, expected {place}")


# Checks that the page of each tab has the focus once Control+Tab or a click shows it, without a click into the page,
# and that it is at its own place. The last tab shows the Settings page with the licenses open, the first one an empty
# page and the second one the New Tab page.
def check_places(page, results):
    page.set_height(LOW_PAGE)
    page.value(f"{SHOWN_PAGE}.scrollTop = {SCROLLED}")
    check_place(page, results, "Settings page scrolled down", [SCROLLED, "summary"])
    page.press_key("Tab", CONTROL)
    check_place(page, results, "Focus on the empty page after Control+Tab", [0, "div"])
    page.press_key("Tab", CONTROL)
    check_place(page, results, "Focus in the search box after Control+Tab", [0, "input"])
    page.send("Input.insertText", {"text": SEARCH})
    check_state(page, results, "Typing after Control+Tab", selected=1, pages=[FOUND_PAGE])
    page.click_element(LAST_TAB, STATE_SECONDS)
    check_place(page, results, "Settings page at its own place after a click on its tab", [SCROLLED, "summary"])
    page.click_element(PLUS, STATE_SECONDS)
    check_place(page, results, "Focus in the search box after a click on the plus", [0, "input"])
    check_moved_tab(page, results)
    page.press_key("Tab", CONTROL | SHIFT)
    check_place(page, results, "Focus in the search box after Control+Shift+Tab", [0, "input"])
    page.set_height()


# Checks that the Settings page, the page of the last tab but one, keeps its place while the user drags its tab past the
# last one.
def check_moved_tab(page, results):
    settings, last = [Rectangle(*area) for area in page.value(LAST_TABS)]
    press(page, middle_of(settings))
    move(page, point_in(last, 0.75))
    release(page, point_in(last, 0.75))
    last_place = len(page.value(STATE)["tabs"]) - 1
    check_state(page, results, "Settings tab dragged to the end", selected=last_place, page_name="Settings")
    check_place(page, results, "Settings page at its own place after the drag of its tab", [SCROLLED, "summary"])


# Checks that the text of the search box is large enough on a touch screen for Safari on an iPhone not to zoom in.
def check_touch_text(page, results):
    page.send("Emulation.setTouchEmulationEnabled", {"enabled": True})
    large = page.waits_for(f"{SEARCH_TEXT_SIZE} >= {UNZOOMED_TEXT_SIZE}", True, STATE_SECONDS)
    results.check("Text size of the search box on a touch screen", large,
        f"the text is {page.value(SEARCH_TEXT_SIZE)} pixels large, expected at least {UNZOOMED_TEXT_SIZE}")
    page.send("Emulation.setTouchEmulationEnabled", {"enabled": False})


# Checks that an error while the New Tab page is drawn shows a message in its place and reaches the error log, and that
# the strip and the other tabs still work.
def check_failed_page(page, results):
    tabs = page.value(STATE)["tabs"]
    page.value(FAIL_SEARCH)
    page.send("Input.insertText", {"text": FAILING_SEARCH})
    shown = page.waits_for(FAILURE_HEADING, ERROR_TITLE, STATE_SECONDS)
    page.value(END_FAILURE)
    page.save_screenshot("Failed-page")
    results.check("Message in place of a page that failed", shown,
        f"the heading in the page is {page.value(FAILURE_HEADING)!r}")
    logged = page.waits_for(ERROR_LOGGED, True, STATE_SECONDS)
    results.check("Error log entry with the place of a drawing error", logged, f"the error log holds it: {logged}")
    page.click_element(FIRST_TAB, STATE_SECONDS)
    check_state(page, results, "Other tabs after a page that failed", tabs=tabs, selected=0, page_name=FOUND_PAGE)


# The fonts in which the browser drew each symbol of the strip, each font as its family name and whether the page
# brought it.
def symbol_fonts(page):
    for domain in ("DOM", "CSS"):
        page.send(f"{domain}.enable")

    document = page.send("DOM.getDocument", {"depth": 0})["root"]["nodeId"]
    symbols = page.send("DOM.querySelectorAll", {"nodeId": document, "selector": STRIP_SYMBOLS})["nodeIds"]
    drawn = [page.send("CSS.getPlatformFontsForNode", {"nodeId": symbol})["fonts"] for symbol in symbols]
    return [[(font["familyName"], font["isCustomFont"]) for font in fonts] for fonts in drawn]


# Runs every check of this file on the started page.
def check_pages(page, results):
    check_status_bar(page, results)
    check_new_tab_page(page, results)
    check_opened_page(page, results)
    check_toasts(page, results)
    check_symbols(page, results)
    check_licenses(page, results)
    check_places(page, results)
    check_touch_text(page, results)
    check_failed_page(page, results)
