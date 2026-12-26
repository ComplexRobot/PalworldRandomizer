# The tab strip as the checks of several files read and use it, for the checks of the browser app: its entries, their
# names, kinds and places, the layout of the strip and of what lies around it, and the tabs that a check adds.
from dataclasses import dataclass

from browser_app import PAGE_AREA, PLUS, TOLERANCE
from browser_desktop_window import WINDOW_PARTS
from cases.geometry import bottom, overlaps, point_in, right
from driver.rectangle import Rectangle

# The space before the app icon, and the room for the language button and the settings button at the end of the strip,
# in CSS pixels.
SPACE_BEFORE_ICON = 12
STRIP_END_WIDTH = 116

# The space between the strip and the page below it, in CSS pixels.
SPACE_ABOVE_PAGE = 4

# Where in another tab a drag moves the pointer, as a fraction of that tab's width: before its middle, so that the
# dragged tab goes before it.
BEFORE_THE_MIDDLE = 0.25

# The property that names an entry of the strip on its element, so that a name also tells that the element stayed.
NAME = "browserCheckName"

# The strip, the area of the language button and the settings button over its end, that button, and the last tab.
STRIP = "document.querySelector('.tab-strip')"
STRIP_END = "document.querySelector('.strip-end')"
SETTINGS_BUTTON = f"{STRIP_END}.lastElementChild"
LAST_TAB = "[...document.querySelectorAll('[role=\"tab\"]')].at(-1)"

# The list of the entries of the strip.
STRIP_LIST = "document.querySelector('.tab-strip [role=\"tablist\"]')"

# Clicks the plus as assistive technology does, which needs no pointer.
CLICK_PLUS = f"{PLUS}.click()"

# Names each entry by its place.
NAME_ENTRIES = f"[...{STRIP_LIST}.children].forEach((entry, place) => {{ entry.{NAME} = place; }})"

# The names of the entries in the order of the strip, null for one that came after NAME_ENTRIES.
NAMES = f"[...{STRIP_LIST}.children].map(entry => entry.{NAME} ?? null)"

# The kinds of the entries in the order of the strip.
KINDS = f"""[...{STRIP_LIST}.children].map(entry =>
    entry.querySelector('.tab') !== null ? 'tab' : entry.querySelector('.undo') !== null ? 'undo' : 'plus')"""

# The place of the selected tab among the entries.
SELECTED = f"[...{STRIP_LIST}.children].findIndex(entry => entry.querySelector('[aria-selected=\"true\"]') !== null)"

# What the page draws: the left, the top, the width and the height of its parts, how many parts of the strip can show a
# scroll bar or lie past its sides, how many elements of the page have a tooltip, and how many tabs show no symbol.
LAYOUT = f"""(() => {{
    const areaOf = element => {{
        const {{ left, top, width, height }} = element.getBoundingClientRect();
        return [left, top, width, height];
    }};
    const strip = {STRIP};
    const parts = [strip, ...strip.querySelectorAll('*')];
    const isScrolling = value => value === 'auto' || value === 'scroll';
    const {{ width, height }} = getComputedStyle(strip, '::before');
    const [stripLeft, stripTop, stripWidth] = areaOf(strip);
    const endWidth = Number.parseFloat(width);
    return {{
        strip: areaOf(strip),
        icon: areaOf(strip.querySelector('.app-icon')),
        end: [stripLeft + stripWidth - endWidth, stripTop, endWidth, Number.parseFloat(height)],
        controls: areaOf({STRIP_END}),
        entries: [...{STRIP_LIST}.children].map(areaOf),
        page: areaOf({PAGE_AREA}),
        window_parts: {WINDOW_PARTS}.map(areaOf),
        scrolling: parts.filter(part => isScrolling(getComputedStyle(part).overflowX)
            || isScrolling(getComputedStyle(part).overflowY)).length + Number(strip.scrollWidth > strip.clientWidth),
        tooltips: document.querySelectorAll('[title], svg title').length,
        bare_tabs: [...strip.querySelectorAll('[role="tab"]')]
            .filter(tab => !(tab.querySelector('.symbol')?.getBoundingClientRect().width > 0)).length,
    }};
}})()"""


# What LAYOUT read, with the entries in the order of the strip, the plus last. The end is the room at the right of the
# first row, and the controls are the area of the language button and the settings button in it.
@dataclass(frozen=True)
class StripLayout:
    strip: Rectangle
    icon: Rectangle
    end: Rectangle
    controls: Rectangle
    entries: list[Rectangle]
    window_parts: list[Rectangle]
    page: Rectangle
    scrolling: int
    tooltips: int
    bare_tabs: int

    # The tops of the rows that hold an entry, from the first down.
    @property
    def rows(self):
        return sorted({entry.top for entry in self.entries})

    # Whether every entry is drawn whole inside the strip.
    @property
    def is_whole(self):
        return all(entry.width > 0 and entry.left >= self.strip.left and right(entry) <= right(self.strip)
            and entry.top >= self.strip.top and bottom(entry) <= bottom(self.strip) for entry in self.entries)

    # Whether each entry lies right after the one before it or starts a row below it.
    @property
    def is_in_order(self):
        return all(abs(entry.left - right(before)) <= TOLERANCE if entry.top == before.top
            else entry.top >= bottom(before) and entry.left == self.strip.left
            for before, entry in zip(self.entries, self.entries[1:]))

    # Whether no entry covers the app icon or the right end of the first row.
    @property
    def is_clear_of_the_ends(self):
        return not any(overlaps(entry, end) for entry in self.entries for end in (self.icon, self.end))

    # The areas of the window buttons and of the move area, from the left, or none in a browser. The page draws no part
    # for the buttons of the system, to which it leaves the space before the move area.
    @property
    def window_areas(self):
        if len(self.window_parts) != 1:
            return sorted(self.window_parts, key=lambda part: part.left)

        move_area, = self.window_parts
        left = self.strip.left
        return [Rectangle(left, move_area.top, move_area.left - left, move_area.height), move_area]

    # Whether the entries, the app icon and the controls leave the window buttons and the move area clear.
    @property
    def is_clear_of_the_window(self):
        return not any(overlaps(part, area) for part in (*self.entries, self.icon, self.controls)
            for area in self.window_areas)

    # Whether each row below the first goes on until the next entry has no room in it.
    @property
    def fills_the_later_rows(self):
        return all(right(before) + entry.width > right(self.strip)
            for before, entry in zip(self.entries, self.entries[1:])
            if entry.top > before.top >= bottom(self.end))

    # Whether nothing stands between the strip and the page.
    @property
    def is_page_next(self):
        return self.page.height > 0 and abs(self.page.top - bottom(self.strip) - SPACE_ABOVE_PAGE) <= TOLERANCE

    # The places of what the ends of the first row show.
    @property
    def ends(self):
        return self.icon, self.end, self.controls

    # Whether the controls lie in the first row and end at the room for the window buttons of the width at the right.
    def controls_end_at(self, room):
        return (0 < self.controls.width <= STRIP_END_WIDTH and self.controls.top == self.strip.top
            and self.controls.height == self.end.height
            and abs(right(self.controls) - (right(self.strip) - room)) <= TOLERANCE)


# The X of the tab at the place among the entries.
def close_button(place):
    return f"{STRIP_LIST}.children[{place}]?.querySelector('.close-tab')"


# The layout of the page now.
def layout_of(page):
    read = page.value(LAYOUT)
    areas = {name: Rectangle(*read[name]) for name in ("strip", "icon", "end", "controls", "page")}
    counts = {name: read[name] for name in ("scrolling", "tooltips", "bare_tabs")}
    lists = {name: [Rectangle(*area) for area in read[name]] for name in ("entries", "window_parts")}
    return StripLayout(**areas, **lists, **counts)


# Adds tabs to the page with one tab or more until it has the count.
def add_tabs(page, count):
    missing = count + 1 - page.value(f"{STRIP_LIST}.children.length")
    page.value(f"for (let count = 0; count < {missing}; count++) {{ {CLICK_PLUS}; }}")
    page.wait_for(f"{STRIP_LIST}.children.length", count + 1)


# Whether the entries get the names in this order.
def check_names(page, names):
    return page.waits_for(NAMES, names)


# The point at the fraction of the width of the area, halfway down.
def halfway_down(area, across):
    return point_in(area, across, 0.5)
