# The checks of the layout of the tab strip and of the dragging of its tabs in a real browser, for browser_subpath.py.
# They run on a started page with one tab, read the places of the drawn elements and drag with the real mouse of the
# browser. The width of the page stands for that of the window. For the desktop windows the page gets the mark of the
# desktop app and the parts that this one draws for its window, which the style of the page then places.
import json
import time
from dataclasses import dataclass

from cases.geometry import bottom, overlaps, right
from driver.rectangle import Rectangle

# The widths of the page in CSS pixels: one with many tabs in a row, one with about four, one whose first row holds one
# tab at most beside its two ends, and one whose first row holds none.
WIDE = 1280
NARROW = 640
ONE_TAB_IN_THE_FIRST_ROW = 490
NO_TAB_IN_THE_FIRST_ROW = 360
PAGE_HEIGHT = 800

# How many tabs the checks add to the first one.
ADDED_TABS = 9

# The space before the app icon, and the room for the language button and the settings button at the end of the strip,
# in CSS pixels.
SPACE_BEFORE_ICON = 12
STRIP_END_WIDTH = 116

# The space between the strip and the page below it, in CSS pixels.
SPACE_ABOVE_PAGE = 4

# The width and the height of the largest picture in the file of the app icon, in pixels.
LARGEST_ICON = [256, 256]

# How far a measured place may lie from the expected one, in CSS pixels.
TOLERANCE = 1

# The seconds to wait for the page to show a state, and those that a state must stay.
STATE_SECONDS = 10
SETTLE_SECONDS = 0.5

# The property that names an entry of the strip on its element, so that a name also tells that the element stayed.
NAME = "browserCheckName"

# The list of the entries of the strip.
LIST = "document.querySelector('.tab-strip [role=\"tablist\"]')"

# Adds the tabs, each with a click on the plus as assistive technology makes it, which needs no pointer.
ADD_TABS = f"for (let count = 0; count < {ADDED_TABS}; count++) {{ {LIST}.lastElementChild.click(); }}"

# Names each entry by its place.
NAME_ENTRIES = f"[...{LIST}.children].forEach((entry, place) => {{ entry.{NAME} = place; }})"

# The names of the entries in the order of the strip, null for one that came after NAME_ENTRIES.
NAMES = f"[...{LIST}.children].map(entry => entry.{NAME} ?? null)"

# The kinds of the entries in the order of the strip.
KINDS = f"""[...{LIST}.children].map(entry =>
    entry.querySelector('.tab') !== null ? 'tab' : entry.querySelector('.undo') !== null ? 'undo' : 'plus')"""

# The place of the selected tab among the entries.
SELECTED = f"[...{LIST}.children].findIndex(entry => entry.querySelector('[aria-selected=\"true\"]') !== null)"

# The size of the picture that the app icon draws, or zeros while it is not loaded.
ICON_PICTURE = "(icon => [icon.naturalWidth, icon.naturalHeight])(document.querySelector('.app-icon'))"

# The parts that the page draws for the window of a desktop app.
WINDOW_PARTS = "[...document.querySelectorAll('.window-buttons, .move-area')]"

# Marks the window with the kind of its buttons, as App.tsx does, and gives it the move area and, for the kind Drawn,
# the three buttons, as WindowControls.tsx does. The system shows those of the kind System.
SHOW_WINDOW = f"""(kind => {{
    const owner = document.querySelector('.window');
    const add = (parent, name) => {{
        const part = document.createElement('div');
        part.className = name;
        parent.append(part);
        return part;
    }};
    {WINDOW_PARTS}.forEach(part => {{ part.remove(); }});
    owner.dataset.windowButtons = kind;

    if (kind === 'Drawn') {{
        const buttons = add(owner, 'window-buttons');
        [1, 2, 3].forEach(() => {{ add(buttons, 'window-button'); }});
    }}

    add(owner, 'move-area');
}})"""

# The X of the first entry, which holds a tab, whether it shows the keyboard focus, and whether no control of the page
# has the focus.
FIRST_CLOSE = f"{LIST}.firstElementChild.querySelector('.close-tab')"
FIRST_CLOSE_FOCUSED = f"{FIRST_CLOSE}.matches(':focus-visible')"
NOTHING_FOCUSED = "document.activeElement === document.body"

# What the page draws: the left, the top, the width and the height of its parts, how many parts of the strip can show a
# scroll bar or lie past its sides, how many elements of the page have a tooltip, and how many tabs show no symbol.
LAYOUT = f"""(() => {{
    const areaOf = element => {{
        const {{ left, top, width, height }} = element.getBoundingClientRect();
        return [left, top, width, height];
    }};
    const strip = document.querySelector('.tab-strip');
    const parts = [strip, ...strip.querySelectorAll('*')];
    const isScrolling = value => value === 'auto' || value === 'scroll';
    const {{ width, height }} = getComputedStyle(strip, '::before');
    const [stripLeft, stripTop, stripWidth] = areaOf(strip);
    const endWidth = Number.parseFloat(width);
    return {{
        strip: areaOf(strip),
        icon: areaOf(strip.querySelector('.app-icon')),
        end: [stripLeft + stripWidth - endWidth, stripTop, endWidth, Number.parseFloat(height)],
        controls: areaOf(document.querySelector('.strip-end')),
        entries: [...{LIST}.children].map(areaOf),
        page: areaOf(document.querySelector('.page-area')),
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


# The layout of the page now.
def layout_of(page):
    read = page.value(LAYOUT)
    areas = {name: Rectangle(*read[name]) for name in ("strip", "icon", "end", "controls", "page")}
    counts = {name: read[name] for name in ("scrolling", "tooltips", "bare_tabs")}
    lists = {name: [Rectangle(*area) for area in read[name]] for name in ("entries", "window_parts")}
    return StripLayout(**areas, **lists, **counts)


# Gives the page the width and waits until it has it.
def set_width(page, width):
    page.set_size(width, PAGE_HEIGHT)
    page.waits_for("innerWidth", width, STATE_SECONDS)


# Runs every check of the strip on the page, which has started and shows one tab.
def check_strip(page, results):
    set_width(page, NARROW)
    one_row = layout_of(page)
    check_first_row(page, one_row, results)
    page.value(ADD_TABS)
    page.waits_for(f"{LIST}.children.length", ADDED_TABS + 2, STATE_SECONDS)
    page.value(NAME_ENTRIES)
    check_rows(page, one_row, results)
    check_undo_item(page, results)
    check_drag_across_rows(page, results)
    check_lost_capture(page, results)
    check_desktop_window(page, results)
    check_added_and_closed_tabs(page, results)
    check_focus_after_close(page, results)


# Checks the ends of the first row in a browser: the app icon lies before the first tab, within its height, and draws
# the largest picture of its file, and neither end keeps room for window buttons, which the page does not show.
def check_first_row(page, layout, results):
    icon, first = layout.icon, layout.entries[0]
    picture = page.value(ICON_PICTURE)
    results.check("The app icon before the first tab", picture == LARGEST_ICON and icon.width > 0
        and right(icon) <= first.left and icon.top >= first.top and bottom(icon) <= bottom(first),
        f"the icon at {icon} draws a picture of {picture} pixels, and the first tab is at {first}")
    parts = len(layout.window_parts)
    results.check("No room for window buttons in a browser", parts == 0 and icon.left == SPACE_BEFORE_ICON
        and layout.end.width == STRIP_END_WIDTH and layout.controls_end_at(0),
        f"the page shows {parts} parts of a window in the layout {layout}")


# Checks that the tabs wrap onto more rows with nothing cut, no scroll bar and the plus right after the last tab, that
# the page gives way and follows the last row with nothing between, as it follows one row, and that a click selects a
# tab of the first row.
def check_rows(page, one_row, results):
    page.save_screenshot("Tabs-in-rows")
    layout = layout_of(page)
    last, plus = layout.entries[-2:]
    results.check("Tabs wrap onto more rows", len(layout.rows) > 1 and layout.is_whole and layout.is_in_order
        and layout.is_clear_of_the_ends, f"the layout is {layout}")
    results.check("The strip shows no scroll bar", layout.scrolling == 0, f"{layout.scrolling} parts can scroll")
    results.check("The plus follows the last tab", plus.top == last.top and abs(plus.left - right(last)) <= TOLERANCE,
        f"the last tab is at {last} and the plus at {plus}")
    results.check("The page gives way to the rows", len(one_row.rows) == 1 and layout.page.height < one_row.page.height,
        f"the page is {one_row.page.height} high under one row and {layout.page.height} under {len(layout.rows)}")
    results.check("Each tab shows a symbol", layout.bare_tabs == 0, f"{layout.bare_tabs} tabs show none")
    click(page, middle_of(layout.entries[0]))
    selected = page.waits_for(SELECTED, 0, STATE_SECONDS)
    clicked = layout_of(page)
    results.check("Nothing between the tabs and the page", selected and one_row.is_page_next and clicked.is_page_next,
        f"under one row at {one_row.strip} the page is at {one_row.page}, and after a click on the first tab, entry "
        f"{page.value(SELECTED)} is selected and the page at {clicked.page} under the rows at {clicked.strip}")


# Checks that the entries stay in their order over the rows with an Undo item among them, that nothing shows a tooltip,
# and that the tab comes back to its place.
def check_undo_item(page, results):
    page.value(f"{LIST}.children[2].querySelector('.close-tab').click()")
    kinds = ["tab"] * 2 + ["undo"] + ["tab"] * (ADDED_TABS - 2) + ["plus"]
    closed = page.waits_for(f"JSON.stringify({KINDS})", compact(kinds), STATE_SECONDS)
    layout = layout_of(page)
    results.check("An Undo item keeps its place over the rows", closed and len(layout.rows) > 1 and layout.is_in_order
        and layout.is_whole, f"the entries are {page.value(KINDS)} in the layout {layout}")
    results.check("Nothing shows a tooltip", layout.tooltips == 0, f"{layout.tooltips} elements have one")
    page.value(f"{LIST}.querySelector('.undo').click()")
    page.waits_for(f"JSON.stringify({KINDS})", compact(["tab"] * (ADDED_TABS + 1) + ["plus"]), STATE_SECONDS)
    page.value(NAME_ENTRIES)


# Checks that a drag of the last tab, in a later row, onto the left half of the first one makes it the first, and that a
# drag from there onto the plus makes it the last, with the plus after it and the same elements all along.
def check_drag_across_rows(page, results):
    layout = layout_of(page)
    last = ADDED_TABS
    press(page, middle_of(layout.entries[last]))
    move(page, point_in(layout.entries[0], 0.25))
    first = check_names(page, [last, *range(last), last + 1])
    release(page, point_in(layout.entries[0], 0.25))
    results.check("A drag moves a tab across rows", first and layout.entries[last].top >= bottom(layout.entries[0]),
        f"the entries are {page.value(NAMES)}, and the dragged tab came from {layout.entries[last]}")
    moved = layout_of(page)
    results.check("The app icon and the controls keep their places", moved.ends == layout.ends,
        f"the ends were at {layout.ends} and are at {moved.ends}")
    press(page, middle_of(moved.entries[0]))
    move(page, middle_of(moved.entries[-1]))
    release(page, middle_of(moved.entries[-1]))
    results.check("A drag onto the plus makes a tab the last", check_names(page, list(range(last + 2))),
        f"the entries are {page.value(NAMES)}")


# Checks that a drag whose strip loses the capture of the pointer moves no tab, with the button still down.
def check_lost_capture(page, results):
    layout = layout_of(page)
    page.value(f"{LIST}.addEventListener('gotpointercapture', event => {{ "
        "globalThis.browserCheckPointer = event.pointerId; }, { once: true })")
    press(page, middle_of(layout.entries[1]))
    move(page, point_in(layout.entries[1], 0.75))
    move(page, point_in(layout.entries[1], 0.7))
    captured = page.value(f"{LIST}.hasPointerCapture(globalThis.browserCheckPointer ?? -1)")

    if captured:
        page.value(f"{LIST}.releasePointerCapture(globalThis.browserCheckPointer)")

    move(page, point_in(layout.entries[0], 0.25))
    move(page, point_in(layout.entries[2], 0.75))
    time.sleep(SETTLE_SECONDS)
    names = page.value(NAMES)
    release(page, point_in(layout.entries[2], 0.75))
    results.check("A lost capture ends the drag", captured and names == list(range(ADDED_TABS + 2)),
        f"the strip {'had' if captured else 'did not have'} the capture, and the entries are then {names}")


# Checks the strip of a desktop window with the buttons of the system at its left, as on macOS, and with those that the
# page draws at its right: the buttons and the move area fill the room at that side alone, the ends of the first row sit
# beside it, a narrow window cuts no tab and covers no end, and the later rows use the whole width.
def check_desktop_window(page, results):
    for kind, is_left in (("System", True), ("Drawn", False)):
        page.value(f"{SHOW_WINDOW}('{kind}')")
        set_width(page, WIDE)
        wide = layout_of(page)
        first, second = wide.window_areas
        room = first.width + second.width
        rooms = (room, 0) if is_left else (0, room)
        filled = (min(first.width, second.width) > 0 and first.left == (0 if is_left else WIDE - room)
            and second.left == right(first))
        ends = (wide.icon.left - SPACE_BEFORE_ICON, wide.end.width - STRIP_END_WIDTH)
        results.check(f"The ends of the first row with the window buttons of the kind {kind}",
            filled and ends == rooms and wide.controls_end_at(rooms[1]) and wide.is_clear_of_the_ends
            and wide.is_clear_of_the_window and wide.is_in_order,
            f"the window buttons and the move area are at {wide.window_areas}, the ends keep {ends} free, and the "
            f"layout is {wide}")
        check_narrow_windows(page, kind, wide, results)


# Checks the narrow windows with the buttons of the kind against the layout of the wide one.
def check_narrow_windows(page, kind, wide, results):
    for width, most_in_first_row in ((NO_TAB_IN_THE_FIRST_ROW, 0), (ONE_TAB_IN_THE_FIRST_ROW, 1)):
        set_width(page, width)
        page.save_screenshot(f"Window-{width}-{kind}")
        narrow = layout_of(page)
        in_first_row = sum(entry.top < bottom(narrow.end) for entry in narrow.entries)
        kept = all(abs(entry.width - before.width) <= TOLERANCE
            for entry, before in zip(narrow.entries, wide.entries))
        reach = max(right(entry) for entry in narrow.entries if entry.top >= bottom(narrow.end))
        results.check(f"A window {width} wide with buttons of the kind {kind}",
            kept and in_first_row <= most_in_first_row and reach > narrow.end.left and narrow.fills_the_later_rows
            and narrow.is_whole and narrow.is_in_order and narrow.is_clear_of_the_ends
            and narrow.is_clear_of_the_window,
            f"{in_first_row} entries are in the first row, the later rows reach {reach}, the tabs "
            f"{'keep' if kept else 'do not keep'} their width, and the layout is {narrow}")


# Checks that every other entry keeps its element and its order, and both ends of the first row their places, when a tab
# is added and when one is closed. The strip is in the last narrow window of check_desktop_window, in several rows.
def check_added_and_closed_tabs(page, results):
    page.value(NAME_ENTRIES)
    before = layout_of(page)
    plus = ADDED_TABS + 1
    page.value(f"{LIST}.lastElementChild.click()")
    added = check_names(page, [*range(plus), None, plus])
    check_kept_strip(page, "An added tab", added, before, results)
    page.value(f"{LIST}.children[1].querySelector('.close-tab').click()")
    closed = check_names(page, [0, None, *range(2, plus), None, plus])
    check_kept_strip(page, "A closed tab", closed, before, results)


# Checks that the entries kept their elements after the change, and the ends of the first row their places from before.
def check_kept_strip(page, change, kept, before, results):
    layout = layout_of(page)
    results.check(f"{change} leaves the other entries and the ends alone", kept and layout.ends == before.ends
        and layout.is_whole and layout.is_in_order and layout.is_clear_of_the_ends,
        f"the entries are {page.value(NAMES)}, the ends were at {before.ends}, and the layout is {layout}")


# Checks that a click of the mouse on the X of the first tab, which has the keyboard focus, closes the tab and gives the
# focus to no other control.
def check_focus_after_close(page, results):
    page.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
    page.value(f"{FIRST_CLOSE}.focus({{ focusVisible: true }})")
    focused = page.value(FIRST_CLOSE_FOCUSED)
    page.click_element(FIRST_CLOSE, STATE_SECONDS)
    closed = page.waits_for(f"{KINDS}[0]", "undo", STATE_SECONDS)
    left = page.value(NOTHING_FOCUSED)
    results.check("A close by the mouse gives the focus to no other control", focused and closed and left,
        f"the X {'had' if focused else 'did not have'} the focus, the entries are {page.value(KINDS)}, and "
        f"{'no control' if left else 'another control'} has the focus then")


# Whether the entries get the names in this order.
def check_names(page, names):
    return page.waits_for(f"JSON.stringify({NAMES})", compact(names), STATE_SECONDS)


# The value as JSON.stringify writes it.
def compact(value):
    return json.dumps(value, separators=(",", ":"))


# The point at the fraction of the width of the area, halfway down.
def point_in(area, across):
    return area.left + area.width * across, area.top + area.height / 2


# The middle of the area.
def middle_of(area):
    return point_in(area, 0.5)


# Clicks the left button at the point.
def click(page, point):
    press(page, point)
    release(page, point)


# Moves the mouse to the point and presses the left button there.
def press(page, point):
    page.send_mouse("mouseMoved", *point, 0)
    page.send_mouse("mousePressed", *point, 1)


# Moves the mouse to the point with the left button down.
def move(page, point):
    page.send_mouse("mouseMoved", *point, 1)


# Releases the left button at the point.
def release(page, point):
    page.send_mouse("mouseReleased", *point, 0)
