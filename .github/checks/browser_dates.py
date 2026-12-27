# The section of Setup about dates and times as several files of the browser checks use it: a date format that is not
# good and its warning, the texts in the boxes of the section, the list of the letters and the examples in a contrast
# theme.
import contextlib
import json

from browser_app import SHOWN_PAGE, TOLERANCE

# The text box with the date format for file names on the page of the selected tab, and the warning beside it.
FORMAT_BOX = f"{SHOWN_PAGE}.querySelector('.dates textarea:not([readonly])')"
WARNING = f"{SHOWN_PAGE}.querySelector('.dates .warning-button')"

# A character that no date format can hold.
REFUSED = ":"

# The labels of the text boxes of the section that hide a part of their text.
CUT_BOXES = f"""[...{SHOWN_PAGE}.querySelectorAll('.dates textarea')]
    .filter(box => box.scrollWidth > box.clientWidth + {TOLERANCE} || box.scrollHeight > box.clientHeight + {TOLERANCE})
    .map(box => box.labels[0].textContent)"""

# Whether the screen shows the whole open message of the warning.
MESSAGE_ON_SCREEN = """(message => {
    const { left, top, right, bottom } = message.getBoundingClientRect();
    return Math.min(left, top, innerWidth - right, innerHeight - bottom) >= 0;
})(document.querySelector('.warning-message:popover-open'))"""

# The list of the letters. LETTERS gives its words that a line break splits, how many columns it has, and whether it is
# wider than its place.
LETTER_LIST = f"{SHOWN_PAGE}.querySelector('.date-letters')"
LETTERS = """(list => {
    const range = document.createRange();
    const texts = document.createTreeWalker(list, NodeFilter.SHOW_TEXT);
    const split = [];

    while (texts.nextNode()) {
        const text = texts.currentNode;
        split.push(...[...text.data.matchAll(/\\S+/g)].filter(({ 0: word, index }) => {
            range.setStart(text, index);
            range.setEnd(text, index + word.length);
            return new Set([...range.getClientRects()].map(part => part.top)).size > 1;
        }).map(([word]) => word));
    }

    const columns = new Set([...list.querySelectorAll('dt, dd')].map(part => part.getBoundingClientRect().left));
    return [split, columns.size, list.scrollWidth > list.clientWidth];
})""" + f"({LETTER_LIST})"

# How many columns the list has: at the usual widths and in a narrow section.
USUAL_COLUMNS = 3
NARROW_COLUMNS = 2

# Whether the border of each text box of the section has the color of the page: those of the two examples, which the
# user can only read, and not that of the date format between them.
HIDDEN_BORDERS = f"""[...{SHOWN_PAGE}.querySelectorAll('.dates textarea')].map(box => getComputedStyle(box).borderColor
    === getComputedStyle(document.querySelector('.window')).backgroundColor)"""

# The parts of the page that scroll, and how far each is down.
SCROLLERS = "[...document.querySelectorAll('.window, .page, .docked-part')]"
PLACES = f"{SCROLLERS}.map(part => part.scrollTop)"


# Scrolls the page to the element, and then clicks or taps it by the press.
def press_in_view(page, element, press):
    page.value(f"{element}.scrollIntoView({{ block: 'center' }})")
    press(element)


# Puts each part that scrolls back at its place after the with block.
@contextlib.contextmanager
def kept_places(page):
    places = page.value(PLACES)
    yield
    page.value(f"{json.dumps(places)}.forEach((top, place) => {{ {SCROLLERS}[place].scrollTop = top; }})")


# Checks under the name of the state that the list of the letters splits no word, fits into its place and has the
# columns.
def check_letters(page, results, state, columns):
    with kept_places(page):
        results.check_value(page, f"Letters of a date format {state}", LETTERS, [[], columns, False])
        page.value(f"{LETTER_LIST}.scrollIntoView()")
        page.save_screenshot(f"Letters-{state.replace(' ', '-')}")


# Checks that a contrast theme draws no border around the examples, which the user can only read.
def check_examples_in_contrast_theme(page, results):
    with kept_places(page):
        page.value(f"{SHOWN_PAGE}.querySelector('.dates').scrollIntoView()")
        page.emulate_contrast_theme(True)
        page.save_screenshot("Dates-in-contrast-theme")
        results.check_value(page, "Examples without a border in a contrast theme", HIDDEN_BORDERS, [True, False, True])
        page.emulate_contrast_theme(False)


# Types REFUSED into the date format, and checks under the name of the state that the warning shows, that each text box
# of the section shows its whole text and that the screen shows the whole message of the warning. Runs the checks of the
# page while the warning shows, and in the end each part that scrolls is back at its place.
def check_bad_format(page, results, state, press, check_page):
    with kept_places(page):
        press_in_view(page, FORMAT_BOX, press)
        page.type_text(REFUSED)
        results.check_value(page, f"Warning at a date format {state}", f"{WARNING} !== null", True)
        results.check_value(page, f"Dates whole {state}", CUT_BOXES, [])
        check_page()
        press_in_view(page, WARNING, press)
        results.check_value(page, f"Message of the warning {state}", MESSAGE_ON_SCREEN, True)
        page.press_key("Escape")
