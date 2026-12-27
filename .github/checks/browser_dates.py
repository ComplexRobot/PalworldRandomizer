# The section of Setup about dates and times as several files of the browser checks use it: a date format that is not
# good and its warning, and the texts in the boxes of the section.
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


# The parts of the page that scroll, and how far each is down.
SCROLLERS = "[...document.querySelectorAll('.window, .page, .docked-part')]"
PLACES = f"{SCROLLERS}.map(part => part.scrollTop)"


# Scrolls the page to the element, and then clicks or taps it by the press.
def press_in_view(page, element, press):
    page.value(f"{element}.scrollIntoView({{ block: 'center' }})")
    press(element)


# Types REFUSED into the date format, and checks under the name of the state that the warning shows, that each text box
# of the section shows its whole text and that the screen shows the whole message of the warning. Runs the checks of the
# page while the warning shows, and in the end each part that scrolls is back at its place.
def check_bad_format(page, results, state, press, check_page):
    places = page.value(PLACES)
    press_in_view(page, FORMAT_BOX, press)
    page.type_text(REFUSED)
    results.check_value(page, f"Warning at a date format {state}", f"{WARNING} !== null", True)
    results.check_value(page, f"Dates whole {state}", CUT_BOXES, [])
    check_page()
    press_in_view(page, WARNING, press)
    results.check_value(page, f"Message of the warning {state}", MESSAGE_ON_SCREEN, True)
    page.press_key("Escape")
    page.value(f"{json.dumps(places)}.forEach((top, place) => {{ {SCROLLERS}[place].scrollTop = top; }})")
