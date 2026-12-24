# The checks of the text size that the user sets in the browser, of a narrow window, of long titles in the tabs and of
# many messages at once in a real browser, for browser_subpath.py. They run on a page with one tab, set the text size as
# the settings of Chromium do and read what the page draws.
import json

from browser_app import PLUS, meet_error, wait_for_start
from browser_history import SET_HISTORY
from browser_languages import LANGUAGE_BUTTON, LIST_IN_WINDOW
from browser_page import PAGE_HEIGHT, PAGE_WIDTH
from browser_pages import PAGES, page_button

# The text size of the browser in CSS pixels: the standard one and one of 200 percent.
STANDARD = 16
LARGE = 32

# The width and the height of the page in CSS pixels: that of a new page, that of the desktop window at its start and
# that of a phone.
WIDE = (PAGE_WIDTH, PAGE_HEIGHT)
WINDOW = (1000, 700)
NARROW = (360, 640)

# How many errors the checks make the page meet, which is the most toasts that it shows, and the message of each, which
# takes more than one line.
MESSAGES = 10
MESSAGE = "This message of the browser check is long enough to take a second line of the toast. It has the number"

# The titles of the two pages in German that begin alike.
GERMAN_TITLES = ["Pal-Spawn-Randomizer: Einstellungen", "Pal-Spawn-Randomizer: Erzeugen"]

# The elements whose font sizes the checks read, and those whose heights they read, each with the CSS pixels that it has
# at the standard text size.
FONT_SIZES = {".tab-title": 13, ".tab .symbol": 16, ".search-box": 13, ".page-button-title": 17,
    ".page-button-description": 12, ".page-button > .symbol": 28}
HEIGHTS = {".tab": 40, ".close-tab": 18, ".strip-end": 46, ".flag": 15, ".status-bar": 26}
SIZES = f"""[...{json.dumps(list(FONT_SIZES))}.map(name =>
    Number.parseFloat(getComputedStyle(document.querySelector(name)).fontSize)),
    ...{json.dumps(list(HEIGHTS))}.map(name => document.querySelector(name).getBoundingClientRect().height)]"""

# The font size of the root element, which is the text size of the browser.
ROOT_SIZE = "getComputedStyle(document.documentElement).fontSize"

# The texts and symbols that the page shows and that the user cannot see whole: those that leave their button, a part
# that hides what leaves it, or the window at a side. A part that scrolls shows what lies above and below. Leaves out
# the titles of the tabs, which end in an ellipsis when they are longer than the window.
CUT_TEXTS = """(() => {
    const leaves = (box, area) => box.left < area.left - 1 || box.right > area.right + 1;
    const passes = (box, area) => box.top < area.top - 1 || box.bottom > area.bottom + 1;
    const isCut = (owner, box) => {
        const button = owner.closest('button')?.getBoundingClientRect() ?? null;
        let scrolls = false;

        if (button !== null && (leaves(box, button) || passes(box, button))) {
            return true;
        }

        for (let part = owner; part !== null; part = part.parentElement) {
            const { overflowX, overflowY } = getComputedStyle(part);
            const area = part.getBoundingClientRect();
            scrolls ||= overflowY === 'auto';

            if (overflowX !== 'visible' && leaves(box, area)
                || !scrolls && overflowY !== 'visible' && passes(box, area)) {
                return true;
            }

            if (part.matches(':popover-open')) {
                break;
            }
        }

        return leaves(box, { left: 0, right: innerWidth });
    };
    const texts = document.createTreeWalker(document.querySelector('#app'), NodeFilter.SHOW_TEXT);
    const cut = [];

    while (texts.nextNode()) {
        const text = texts.currentNode;
        const range = document.createRange();
        range.selectNodeContents(text);

        if (text.parentElement.checkVisibility() && text.parentElement.closest('.tab-title') === null
            && isCut(text.parentElement, range.getBoundingClientRect())) {
            cut.push(text.data);
        }
    }

    return cut;
})()"""

# The title of each tab and whether the tab shows it whole.
WHOLE_TITLES = """[...document.querySelectorAll('.tab-title')]
    .map(title => [title.textContent, title.scrollWidth <= title.clientWidth])"""

# Whether the content of the window holds each toast whole, from the oldest to the newest.
SHOWN_TOASTS = """(() => {
    const content = document.querySelector('.content').getBoundingClientRect();
    return [...document.querySelectorAll('.toast')].map(toast => toast.getBoundingClientRect())
        .map(toast => toast.left >= content.left && toast.right <= content.right && toast.top >= content.top
            && toast.bottom <= content.bottom);
})()"""

NEWEST_TOAST = "[...document.querySelectorAll('.toast')].at(-1)"

# Whether the stack of the toasts takes the pointer beside them.
STACK_POINTER = "getComputedStyle(document.querySelector('.toast-stack')).pointerEvents"


# Sets the text size of the browser in CSS pixels, as its settings do, and waits until the page has it.
def set_text_size(page, pixels):
    page.send("Page.setFontSizes", {"fontSizes": {"standard": pixels}})
    page.wait_for(ROOT_SIZE, f"{pixels}px")


# Checks that the texts, the symbols and the parts that hold them have their sizes at the standard text size and grow
# with it.
def check_sizes(page, results):
    standard = [*FONT_SIZES.values(), *HEIGHTS.values()]

    for pixels in (STANDARD, LARGE):
        set_text_size(page, pixels)
        results.check_value(page, f"Sizes at a text size of {pixels} pixels", SIZES,
            [size * pixels / STANDARD for size in standard])


# Checks at both text sizes, in a wide and in a narrow window, that the New Tab page with history buttons and the open
# language list cut nothing, and that the list lies below its button and in the window.
def check_new_tab_page(page, results):
    page.value(SET_HISTORY)

    for pixels, size in ((pixels, size) for pixels in (STANDARD, LARGE) for size in (WIDE, NARROW)):
        state = f"at a text size of {pixels} pixels in a window {size[0]} wide"
        set_text_size(page, pixels)
        page.set_size(*size)
        results.check_value(page, f"New Tab page whole {state}", CUT_TEXTS, [])
        page.save_screenshot(f"Text-{pixels}-{size[0]}")
        page.click_element(LANGUAGE_BUTTON)
        results.check_value(page, f"Language list in the window {state}", LIST_IN_WINDOW, [True] * 4)
        results.check_value(page, f"Language list whole {state}", CUT_TEXTS, [])
        page.save_screenshot(f"Text-{pixels}-{size[0]}-list")
        page.press_key("Escape")


# Opens the two pages whose titles begin alike, each in a tab of its own, and checks at the standard text size that the
# tabs show the titles whole, in English and in German.
def check_long_titles(page, results):
    set_text_size(page, STANDARD)
    page.set_size(*WINDOW)
    titles = PAGES[:2]
    page.click_element(page_button(titles[0]))
    page.click_element(PLUS)
    page.click_element(page_button(titles[1]))
    results.check_value(page, "Titles that begin alike", WHOLE_TITLES, [[title, True] for title in titles])
    page.value(f"""{json.dumps(GERMAN_TITLES)}.forEach((title, place) => {{
        document.querySelectorAll('.tab-title')[place].firstChild.data = title;
    }})""")
    results.check_value(page, "German titles that begin alike", WHOLE_TITLES,
        [[title, True] for title in GERMAN_TITLES])
    page.save_screenshot("Long-titles")


# Checks that one toast leaves the pointer to the page beside it, and that more toasts than the window has room for show
# the newest one, scroll to the oldest one and take the pointer for their scroll bar. A narrow window cuts none at both
# text sizes.
def check_many_toasts(page, results):
    page.value(meet_error(f"{MESSAGE} 1."))
    results.check_value(page, "One toast leaves the pointer to the page", f"[{SHOWN_TOASTS}, {STACK_POINTER}]",
        [[True], "none"])

    for number in range(2, MESSAGES + 1):
        page.value(meet_error(f"{MESSAGE} {number}."))

    results.check_value(page, "The newest of many toasts", f"(shown => [shown.length, shown[0], shown.at(-1)])"
        f"({SHOWN_TOASTS})", [MESSAGES, False, True])
    results.check_value(page, "Many toasts take the pointer", STACK_POINTER, "auto")
    page.save_screenshot("Many-toasts")
    middle = page.area_of(NEWEST_TOAST).center
    page.send("Input.dispatchMouseEvent",
        {"type": "mouseWheel", "x": middle.left, "y": middle.top, "deltaX": 0, "deltaY": -5000})
    results.check_value(page, "The oldest of many toasts after the wheel", f"{SHOWN_TOASTS}[0]", True)
    page.save_screenshot("Many-toasts-scrolled")
    page.set_size(*NARROW)

    for pixels in (STANDARD, LARGE):
        set_text_size(page, pixels)
        results.check_value(page, f"Toasts whole in a narrow window at a text size of {pixels} pixels", CUT_TEXTS, [])
        page.save_screenshot(f"Many-toasts-{pixels}-{NARROW[0]}")


# Runs every check of this file on the page once the app runs.
def check_text_size(page, results):
    wait_for_start(page)
    check_sizes(page, results)
    check_new_tab_page(page, results)
    check_long_titles(page, results)
    check_many_toasts(page, results)
