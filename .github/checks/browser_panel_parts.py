# The parts of a page with panels as several files of the browser checks read and use them: which of them the page shows
# and where, what the checks put into them, type, mark and scroll, and the buttons that hide, move and open a panel.
import json
from dataclasses import dataclass

from browser_app import IS_VISIBLE, PLUS, SHOWN_PAGE, TOLERANCE, page_button
from browser_page import ROOT_SIZE, shown
from cases.new_tab_page import PAGES
from cases.panel_names import hide_name, move_name

# A page with a panel above its main part and one at the right of both, and the titles of the two.
PAGE = PAGES[1]
MAIN = "Main"
ABOVE = "Generation status"
RIGHT = "Results"

# How many parts the page has, and their places in the order of the document.
PART_COUNT = 3
ABOVE_PLACE, MAIN_PLACE, RIGHT_PLACE = range(PART_COUNT)

# The width of a strip and the least width and height of a part with its border, in the text size of the browser, which
# is the size of the root element.
STRIP_SIZE = 2
LEAST_WIDTH = 20
LEAST_HEIGHT = 10

# The list of the elements that hold the parts and scroll them, in the order of the document.
PARTS = f"[...{SHOWN_PAGE}.querySelectorAll('.docked-part, .panel-body')]"

# The text size of the browser and the width of a border, which is larger while the page has a touch screen, in CSS
# pixels.
TEXT_SIZE = f"Number.parseFloat({ROOT_SIZE})"
BORDER_WIDTH = ("Number.parseFloat(getComputedStyle(document.documentElement)"
    ".getPropertyValue('--docked-border-width'))")

# The width and the height of the page, the text size and the width of a border, in CSS pixels.
ROOM = f"[{SHOWN_PAGE}.clientWidth, {SHOWN_PAGE}.clientHeight, {TEXT_SIZE}, {BORDER_WIDTH}]"

# The function that gives what is wrong with the parts that the page shows, compared with the left, the top, the width
# and the height in the page of each part that it should show. An open panel goes by its title, and a strip by how it
# stands and its title.
PART_FAULTS = f"""(expected => {{
    const page = {SHOWN_PAGE};
    const {{ left, top }} = page.getBoundingClientRect();
    const nameOf = part => {{
        const title = part.querySelector('.panel-title, .panel-strip-title');
        const isUpright = title !== null && getComputedStyle(title).writingMode === 'vertical-rl';
        const kind = !part.matches('.panel-strip') ? '' : isUpright ? 'Upright strip ' : 'Low strip ';
        return title === null ? '{MAIN}' : kind + title.textContent;
    }};
    const shown = [...page.querySelectorAll('.docked-part, .docked-panel, .panel-strip')].filter({IS_VISIBLE});
    const areas = Object.fromEntries(shown.map(part => {{
        const area = part.getBoundingClientRect();
        return [nameOf(part), [area.left - left, area.top - top, area.width, area.height]];
    }}));
    const isRight = name => expected[name]?.every((length, place) =>
        Math.abs(length - (areas[name]?.[place] ?? NaN)) <= {TOLERANCE}) ?? false;
    return [...new Set([...Object.keys(expected), ...Object.keys(areas)])].filter(name => !isRight(name))
        .map(name => `${{name}} at ${{areas[name] ?? 'no place'}}, expected ${{expected[name] ?? 'none'}}`);
}})"""

# The height of the space that the checks put into each part, in CSS pixels, which is higher than the page.
CONTENT_HEIGHT = 2000

# Puts a text box, the space and a button into each part. The sizes are those of a control that a finger hits.
FILL_PARTS = f"""{PARTS}.forEach((part, place) => {{
    const box = document.createElement('input');
    const space = document.createElement('div');
    const end = document.createElement('button');
    box.ariaLabel = `Text ${{place}}`;
    end.textContent = `End ${{place}}`;
    space.style.height = '{CONTENT_HEIGHT}px';
    [box, end].forEach(control => {{
        control.style.display = 'block';
        control.style.width = '6rem';
        control.style.height = '2rem';
    }});
    (part.querySelector('.main-part') ?? part).append(box, space, end);
}})"""

# The text that a check types into each box, the marked part of it, and the pixels by which each part is scrolled down.
TYPED = "typed"
MARKED = [1, 3]
SCROLLED = 30

# Marks the part of the text in each box and scrolls each part.
MARK_AND_SCROLL = f"""{PARTS}.forEach(part => {{
    part.querySelector('input').setSelectionRange(...{MARKED});
    part.scrollTop = {SCROLLED};
}})"""

# The text, the ends of the marked text and the scroll position of each part, also of a hidden one.
KEPT = f"""{PARTS}.map(part => {{
    const {{ value, selectionStart, selectionEnd }} = part.querySelector('input') ?? {{}};
    return [value, selectionStart, selectionEnd, part.scrollTop];
}})"""
ALL_KEPT = [[TYPED, *MARKED, SCROLLED]] * PART_COUNT

# The name of the control with the focus, or null while none has it.
FOCUSED = """(focused => focused === document.body ? null : focused.ariaLabel ?? focused.textContent)(
    document.activeElement)"""


# The size of a page, its text size and the width of a border in it, with the areas of the parts of PAGE in each of its
# arrangements. A part ends before the border at its right side or its bottom.
@dataclass(frozen=True)
class _PageRoom:
    width: float
    height: float
    text_size: float
    border: float

    # The width of an upright strip, which is the height of a low one.
    @property
    def strip(self):
        return STRIP_SIZE * self.text_size

    # Where the panel at the right starts, which has a quarter of the width or the least width.
    @property
    def right_start(self):
        return self.width - max(self.width / 4, LEAST_WIDTH * self.text_size)

    # Both panels are open.
    @property
    def all_open(self):
        left, low = self.right_start, max(self.height / 4, LEAST_HEIGHT * self.text_size)
        return {MAIN: [0, low, left - self.border, self.height - low],
            ABOVE: [0, 0, left - self.border, low - self.border],
            RIGHT: [left, 0, self.width - left, self.height]}

    # The panel above the main part is hidden.
    @property
    def above_hidden(self):
        left = self.right_start
        return {MAIN: [0, self.strip, left - self.border, self.height - self.strip],
            f"Low strip {ABOVE}": [0, 0, left, self.strip], RIGHT: [left, 0, self.width - left, self.height]}

    # Both panels are hidden, as at first in a small page.
    @property
    def all_hidden(self):
        left = self.width - self.strip
        return {MAIN: [0, self.strip, left, self.height - self.strip], f"Low strip {ABOVE}": [0, 0, left, self.strip],
            f"Upright strip {RIGHT}": [left, 0, self.strip, self.height]}

    # The page is small, and the panel ABOVE takes the place of the main part.
    @property
    def above_covers(self):
        left = self.width - self.strip
        return {ABOVE: [0, 0, left, self.height], f"Upright strip {RIGHT}": [left, 0, self.strip, self.height]}

    # The page is small, and the panel RIGHT takes the place of the main part.
    @property
    def right_covers(self):
        return {RIGHT: [0, self.strip, self.width, self.height - self.strip],
            f"Low strip {ABOVE}": [0, 0, self.width, self.strip]}


# The room of the page now.
def room_of(page):
    return _PageRoom(*page.value(ROOM))


# The button of the name in the header of a panel.
def header_button(name):
    return (f"[...{SHOWN_PAGE}.querySelectorAll('.panel-header button')]"
        f".find(button => button.ariaLabel === {json.dumps(name)})")


# The button that hides the panel with the title.
def hide_button(title):
    return header_button(hide_name(title))


# The button that opens the menu of the places of the panel with the title.
def move_button(title):
    return header_button(move_name(title))


# The strip of the panel with the title.
def strip_of(title):
    return (f"[...{SHOWN_PAGE}.querySelectorAll('.panel-strip')]"
        f".find(strip => strip.textContent === {json.dumps(title)})")


# The element that scrolls the part at the place in the document.
def part_at(place):
    return f"{PARTS}[{place}]"


# The text box in the part at the place in the document.
def box_in(place):
    return f"{part_at(place)}.querySelector('input')"


# Opens the page with the title in a new tab, once the window has scrolled to the button of the page.
def open_in_new_tab(page, title):
    button = page_button(title)
    page.click_element(PLUS)
    page.area_of(button)
    page.click_element(shown(page, button))


# Opens the page with the two panels with the way to press a button, and puts the contents into each part.
def open_page(page, press):
    press(page_button(PAGE))
    page.wait_for(f"{PARTS}.length", PART_COUNT)
    page.value(FILL_PARTS)
    page.wait_for(f"{part_at(RIGHT_PLACE)}.scrollHeight > {part_at(RIGHT_PLACE)}.clientHeight", True)


# Types into the text box of the part at each of the places in their order, marks a part of the text in each box and
# scrolls the parts. The box at the last place has the focus then.
def use_parts(page, places):
    for place in places:
        page.click_element(box_in(place))
        page.type_text(TYPED)

    page.value(MARK_AND_SCROLL)


# Opens the panel with the title by a click on its strip, once the window has scrolled to the strip.
def open_by_strip(page, title):
    page.click_element(shown(page, strip_of(title)))
    page.wait_for(f"{IS_VISIBLE}({hide_button(title)})", True)


# Checks under the name that the page shows exactly the parts of the areas, and that the control of the name has the
# focus.
def check_parts(page, results, name, areas, focused):
    results.check_value(page, name, f"[{PART_FAULTS}({json.dumps(areas)}), {FOCUSED}]", [[], focused])


# Checks that each part still has the typed text, the marked text and the scroll position.
def check_kept(page, results, state):
    results.check_value(page, f"Contents kept {state}", KEPT, ALL_KEPT)
