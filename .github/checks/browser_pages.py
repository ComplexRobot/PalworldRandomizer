# The checks of the New Tab page, the title of the window, the page of the selected tab, the toasts, the status bar, the
# symbols of the strip, the licenses of the Settings page, the focus and the scroll position of each page and a page
# that fails in a real browser, for browser_subpath.py. They run on a page with one tab whose title CHANGE_TITLE changed
# before the start, click and type with the real mouse and keyboard of the browser and read what it draws.
import json

from browser_app import (APP_RING, CLOSE_TOAST, FONT_SIZE_OF, NOT_IN_HIDDEN, PLUS, SEARCH_BOX, SHOWN_PAGE, TOASTS,
    meet_error, page_button, wait_for_start)
from browser_category_parts import LICENSES_CATEGORY, category_button
from browser_page import CONTROL, NEXT_DRAWN, SHIFT
from browser_panel_parts import open_in_new_tab
from browser_strip_layout import LAST_TAB
from cases.geometry import point_in
from cases.new_tab_page import FOUND_PAGE, FOUND_PANEL, NEW_TAB, PAGES, SEARCH, SETTINGS_PAGE
from cases.tab_cases import PAST_THE_MIDDLE
from driver.app_data import APP_TITLE

# A search that finds no page.
UNKNOWN_SEARCH = "no such page"

# A script that gives each document another title before the app starts, so that only the app can bring the title of the
# window back.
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
FIRST_TAB = "document.querySelector('[role=\"tab\"]')"
LAST_TAB_BUT_ONE = "[...document.querySelectorAll('[role=\"tab\"]')].at(-2)"

# The function that gives the lines of the text that hold more than spaces.
FILLED_LINES = "(text => text.split('\\n').filter(line => line.trim() !== ''))"

# The lines of the text that a selection of the whole page holds.
SELECTED_LINES = """(selection => {
    selection.selectAllChildren(document.body);
    const lines = """ + FILLED_LINES + """(String(selection));
    selection.removeAllRanges();
    return lines;
})(getSelection())"""

# The section with the licenses on the Settings page of the selected tab: its name, which opens it, the times in
# milliseconds at which the page asked for the file with the licenses, and whether the open section shows a text that
# names a package of the UI and can scroll.
LICENSES = f"{SHOWN_PAGE}?.querySelector('.licenses{NOT_IN_HIDDEN} > summary')"
LICENSE_REQUESTS = """performance.getEntriesByType('resource')
    .filter(entry => entry.name.endsWith('/Assets/Notices.txt')).map(entry => entry.startTime)"""
SHOWS_LICENSES = f"""(box => box !== null && /^react-dom [0-9.]+ [(]MIT[)]$/m.test(box.value)
    && box.scrollHeight > box.clientHeight)({SHOWN_PAGE}.querySelector('.licenses[open] > .licenses-text'))"""

# The character of the symbol of each page, by its title, and the family name in the file of the symbol font.
SYMBOLS = dict(zip((NEW_TAB, *PAGES), ("\uF462", "\uF587", "\uEF36", "\uF2EF", "\uF6A9"), strict=True))
SYMBOL_FONT = "FluentSystemIcons-Regular"

# The lines of FOUND_PAGE, which holds only a panel so far: the symbol before its title, the title and the symbols of
# the buttons that move and hide it.
FOUND_LINES = ["\uE9F8", FOUND_PANEL, "\uE824", "\uEBD0"]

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
# page area lies below the strip, the title of the tab that names it and the lines that it shows, the titles of the page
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
        page_lines: """ + FILLED_LINES + """(pageArea.innerText),
        pages: textsOf('.page-button-title'),
        described: shown('.page-button').filter(button => isBelow(button.querySelector('.page-button-description'),
            button.querySelector('.page-button-title'))).length,
        no_match: shown('.no-matches').some(text => areaOf(text).height > 0),
        history_buttons: shown('.history-buttons button').length,
        toasts: """ + TOASTS + """,
        toasts_over_page: shown('.toast').map(areaOf).filter(toast => toast.left >= page.left
            && toast.right <= page.right && toast.top >= page.top && toast.bottom <= page.bottom).length,
    };
})()"""

# The element that scrolls the main part of the page of the selected tab: the page itself when it has no panels.
SCROLLER = f"(page => page.querySelector('.docked-part') ?? page)({SHOWN_PAGE})"

# The place of the page of the selected tab: the pixels by which its main part is scrolled down, and the name of the tag
# of its element with the focus, which is div for the page itself and for its main part, or null while the focus is
# elsewhere.
PLACE = f"""(page => [{SCROLLER}.scrollTop, page.contains(document.activeElement) ? document.activeElement.localName
    : null])({SHOWN_PAGE})"""

# A height of the window that is too low for the Settings page with its open licenses and for each category of the
# Randomizer Settings page, and the pixels by which the checks scroll a page down, both in CSS pixels.
LOW_PAGE = 400
SCROLLED = 40

# The style and the width of the outline of the search box.
SEARCH_OUTLINE = f"(style => [style.outlineStyle, style.outlineWidth])(getComputedStyle({SEARCH_BOX}))"

# The smallest size of a text in pixels at which Safari on an iPhone does not zoom in.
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


# Checks under the name that the page shows each value of the expected ones, by their names in STATE, in time.
def check_state(page, results, name, **expected):
    named = f"(state => Object.fromEntries({json.dumps([*expected])}.map(name => [name, state[name]])))({STATE})"
    passed = page.waits_for(named, expected)
    results.check(name, passed, f"the page shows {json.dumps(page.value(STATE))}, expected {json.dumps(expected)}")


# Checks the New Tab page: its buttons, the focus in its search box right after the start, a search that finds no page
# and one that finds a page.
def check_new_tab_page(page, results):
    page.emulate_focus()
    check_state(page, results, "Page buttons with the description below the title", tabs=[NEW_TAB], pages=PAGES,
        described=len(PAGES), no_match=False, history_buttons=0)
    check_state(page, results, "Window title from the app", window_title=APP_TITLE, pages=PAGES)
    page.save_screenshot("New-Tab-page")
    check_place(page, results, "Focus in the search box right after the start", [0, "input"])
    check_focus_ring(page, results)
    page.type_text(UNKNOWN_SEARCH)
    check_state(page, results, "Search that no page matches", pages=[], no_match=True)
    page.value(f"{SEARCH_BOX}.select()")
    page.type_text(SEARCH)
    check_state(page, results, "Search that finds a page", pages=[FOUND_PAGE], no_match=False)


# Checks that the search box, which has the focus, shows a ring in a contrast theme.
def check_focus_ring(page, results):
    page.emulate_contrast_theme(True)
    page.save_screenshot("Search-box-in-contrast-theme")
    style, width = page.value(SEARCH_OUTLINE)
    page.emulate_contrast_theme(False)
    results.check("Focus ring of the search box in a contrast theme", style == APP_RING and width != "0px",
        f"the outline is {style} and {width} wide")


# Checks that a click on the button of the found page, whose main part is empty, opens the page in the same tab, and
# that the page below the strip is that of the selected tab.
def check_opened_page(page, results):
    page.click_element(page_button(FOUND_PAGE))
    check_state(page, results, "Page opened in the same tab", tabs=[FOUND_PAGE], selected=0,
        page_name=FOUND_PAGE, page_lines=FOUND_LINES, pages=[], history_buttons=0)
    check_state(page, results, "Window title with an opened page", window_title=APP_TITLE, page_name=FOUND_PAGE)
    page.click_element(PLUS)
    check_state(page, results, "Page of a new tab", tabs=[FOUND_PAGE, NEW_TAB], selected=1, page_name=NEW_TAB,
        pages=PAGES, page_below_strip=True)
    page.click_element(FIRST_TAB)
    check_state(page, results, "Page of the clicked tab", tabs=[FOUND_PAGE, NEW_TAB], selected=0,
        page_name=FOUND_PAGE, page_lines=FOUND_LINES, pages=[], page_below_strip=True)


# Checks that each error of the page shows a toast over the page, that a selection of the whole page holds the texts of
# the toasts and nothing of a button or of the header by which the user drags the panel, and that the X of the first
# toast closes it alone.
def check_toasts(page, results):
    page.value(meet_error(FIRST_ERROR))
    page.value(meet_error(SECOND_ERROR))
    check_state(page, results, "Toasts over the page",
        toasts=[[ERROR_TITLE, FIRST_ERROR], [ERROR_TITLE, SECOND_ERROR]], toasts_over_page=2)
    page.save_screenshot("Toasts")
    results.check_value(page, "Selection without the buttons", SELECTED_LINES,
        [ERROR_TITLE, FIRST_ERROR, ERROR_TITLE, SECOND_ERROR])
    page.click_element(CLOSE_TOAST)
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
        open_in_new_tab(page, title)

    looks = [[title, SYMBOLS[title], True] for title in (FOUND_PAGE, NEW_TAB, *others)]
    shown = page.waits_for(TAB_LOOKS, looks)
    results.check("Symbol of the page on each tab", shown, f"the tabs show {page.value(TAB_LOOKS)}, expected {looks}")
    fonts = drawn_fonts(page, STRIP_SYMBOLS)
    results.check("Symbols in the symbol font", len(fonts) > len(looks)
        and all(font == [(SYMBOL_FONT, True)] for font in fonts),
        f"the family and whether the page brings the font, for each symbol: {fonts}")


# Opens the category of the licenses on the Settings page, the page of the selected tab, and checks that the page loads
# them only when the user opens the section in it. The browser may list a request only after the page has its answer, so
# the times of the requests tell which of them came before the click.
def check_licenses(page, results):
    page.click_element(category_button(LICENSES_CATEGORY))
    page.wait_for(f"{LICENSES} !== null", True)
    clicked = page.value("performance.now()")
    page.click_element(LICENSES)
    shown = page.waits_for(SHOWS_LICENSES, True)
    asked = page.waits_for(f"{LICENSE_REQUESTS}.length > 0", True)
    early = page.value(f"{LICENSE_REQUESTS}.some(time => time < {clicked})")
    results.check("Licenses not loaded before the user opens them", early is False,
        f"the page asked for Assets/Notices.txt already: {early}")
    results.check("Licenses in the open section", shown and asked,
        f"the section shows the licenses as a text that scrolls: {shown}, the page asked for them: {asked}")
    page.save_screenshot("Licenses")


# Scrolls the main part of the page of the selected tab down by the pixels, and waits until it is there and the browser
# told the page so.
def scroll_down(page, pixels=SCROLLED):
    page.value(f"{SCROLLER}.scrollTop = {pixels}")
    page.wait_for(f"{SCROLLER}.scrollTop", pixels)
    page.value(NEXT_DRAWN)


# Checks that the selected page is at the place that PLACE gives.
def check_place(page, results, name, place):
    reached = page.waits_for(PLACE, place)
    results.check(name, reached, f"the page is at {page.value(PLACE)}, expected {place}")


# Checks that the page of each tab has the focus once Control+Tab or a click shows it, without a click into the page,
# and that it is at its own place. The last tab shows the Settings page with the licenses open, the first one a page
# without a text box and the second one the New Tab page.
def check_places(page, results):
    page.set_size(height=LOW_PAGE)
    page.value(f"{SCROLLER}.scrollTop = {SCROLLED}")
    check_place(page, results, "Settings page scrolled down", [SCROLLED, "summary"])
    page.press_key("Tab", CONTROL)
    check_place(page, results, "Focus on the page without a text box after Control+Tab", [0, "div"])
    page.press_key("Tab", CONTROL)
    check_place(page, results, "Focus in the search box after Control+Tab", [0, "input"])
    page.type_text(SEARCH)
    check_state(page, results, "Typing after Control+Tab", selected=1, pages=[FOUND_PAGE])
    page.click_element(LAST_TAB)
    check_place(page, results, "Settings page at its own place after a click on its tab", [SCROLLED, "summary"])
    page.click_element(PLUS)
    check_place(page, results, "Focus in the search box after a click on the plus", [0, "input"])
    check_moved_tab(page, results)
    page.press_key("Tab", CONTROL | SHIFT)
    check_place(page, results, "Focus in the search box after Control+Shift+Tab", [0, "input"])

    for key in ("Enter", "Space"):
        page.value(f"{PLUS}.focus()")
        page.press_key(key)
        check_place(page, results, f"Focus in the search box after {key} on the plus", [0, "input"])

    page.set_size()


# Checks that the Settings page, the page of the last tab but one, keeps its place while the user drags its tab past the
# last one.
def check_moved_tab(page, results):
    page.drag_by_mouse(page.area_of(LAST_TAB_BUT_ONE).center, point_in(page.area_of(LAST_TAB), PAST_THE_MIDDLE, 0.5))
    last_place = len(page.value(STATE)["tabs"]) - 1
    check_state(page, results, "Settings tab dragged to the end", selected=last_place, page_name=SETTINGS_PAGE)
    check_place(page, results, "Settings page at its own place after the drag of its tab", [SCROLLED, "summary"])


# Checks under the name that the text of the box of the expression is large enough for Safari on an iPhone not to zoom
# in. It waits for the size, since the text grows only once the touch screen is there.
def check_text_size(page, results, name, box):
    size = f"{FONT_SIZE_OF}({box})"
    large = page.waits_for(f"{size} >= {UNZOOMED_TEXT_SIZE}", True)
    results.check(name, large, f"the text is {page.value(size)} pixels large, expected at least {UNZOOMED_TEXT_SIZE}")


# Checks on a touch screen that the text of the search box is large enough for Safari on an iPhone not to zoom in, and
# that a page that comes on the screen takes the focus itself, since the focus in its search box can bring up the
# on-screen keyboard. The New Tab page that shows then gets the focus in its search box again.
def check_touch_screen(page, results):
    with page.touch_screen():
        check_text_size(page, results, "Text size of the search box on a touch screen", SEARCH_BOX)
        page.press_key("Tab", CONTROL)
        page.press_key("Tab", CONTROL | SHIFT)
        check_place(page, results, "Focus on the New Tab page itself on a touch screen", [0, "div"])

    page.click_element(SEARCH_BOX)


# Checks that an error while the New Tab page is drawn shows a message in its place and reaches the error log, and that
# the strip and the other tabs still work.
def check_failed_page(page, results):
    tabs = page.value(STATE)["tabs"]
    page.value(FAIL_SEARCH)
    page.type_text(FAILING_SEARCH)
    shown = page.waits_for(FAILURE_HEADING, ERROR_TITLE)
    page.value(END_FAILURE)
    page.save_screenshot("Failed-page")
    results.check("Message in place of a page that failed", shown,
        f"the heading in the page is {page.value(FAILURE_HEADING)!r}")
    logged = page.waits_for(ERROR_LOGGED, True)
    results.check("Error log entry with the place of a drawing error", logged, f"the error log holds it: {logged}")
    page.click_element(FIRST_TAB)
    check_state(page, results, "Other tabs after a page that failed", tabs=tabs, selected=0, page_name=FOUND_PAGE)


# The fonts in which the browser drew each element that the selector finds, each font as its family name and whether the
# page brought it.
def drawn_fonts(page, selector):
    for domain in ("DOM", "CSS"):
        page.send(f"{domain}.enable")

    document = page.send("DOM.getDocument", {"depth": 0})["root"]["nodeId"]
    elements = page.send("DOM.querySelectorAll", {"nodeId": document, "selector": selector})["nodeIds"]
    drawn = [page.send("CSS.getPlatformFontsForNode", {"nodeId": element})["fonts"] for element in elements]
    return [[(font["familyName"], font["isCustomFont"]) for font in fonts] for fonts in drawn]


# Runs every check of this file on the page once the app runs.
def check_pages(page, results):
    wait_for_start(page)
    check_status_bar(page, results)
    check_new_tab_page(page, results)
    check_opened_page(page, results)
    check_toasts(page, results)
    check_symbols(page, results)
    check_licenses(page, results)
    check_places(page, results)
    check_touch_screen(page, results)
    check_failed_page(page, results)
