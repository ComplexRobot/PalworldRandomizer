# The checks of the layout of the tab strip, of the dragging of its tabs and of the focus that the mouse leaves in the
# page in a real browser, for browser_subpath.py. They run on a page with one tab, read the places of the drawn elements
# and drag with the real mouse of the browser. The width of the page stands for that of the window. For the desktop
# windows the page gets the mark of the desktop app and the parts that this one draws for its window, which the style of
# the page then places.
import time
from dataclasses import dataclass

from browser_app import SEARCH_BOX, wait_for_start
from browser_page import PAGE_WIDTH
from cases.geometry import bottom, overlaps, point_in, right
from cases.tab_cases import PAST_THE_MIDDLE
from driver.point import Point
from driver.rectangle import Rectangle

# The widths of the page in CSS pixels beside PAGE_WIDTH, which holds many tabs in a row: one with about four, one whose
# first row holds one tab at most beside its two ends, and one whose first row holds none.
NARROW = 640
ONE_TAB_IN_THE_FIRST_ROW = 490
NO_TAB_IN_THE_FIRST_ROW = 360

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

# How far below the top of a row a press has to hit a tab, and how far beside the middle of an X, which is drawn 18
# pixels wide, a finger has to hit it, in CSS pixels.
TOP_INSET = 1
FINGER_REACH = 15

# How far a measured place may lie from the expected one, in CSS pixels.
TOLERANCE = 1

# Where in another tab a drag moves the pointer, as a fraction of that tab's width: before its middle, so that the
# dragged tab goes before it. And a little back from PAST_THE_MIDDLE, still past the middle.
BEFORE_THE_MIDDLE = 0.25
A_LITTLE_BACK = 0.7

# The seconds that a state must stay.
SETTLE_SECONDS = 0.5

# The property that names an entry of the strip on its element, so that a name also tells that the element stayed.
NAME = "browserCheckName"

# The list of the entries of the strip.
LIST = "document.querySelector('.tab-strip [role=\"tablist\"]')"

# Clicks the plus as assistive technology does, which needs no pointer, and adds the tabs that way.
CLICK_PLUS = f"{LIST}.lastElementChild.querySelector('button').click()"
ADD_TABS = f"for (let count = 0; count < {ADDED_TABS}; count++) {{ {CLICK_PLUS}; }}"

# Names each entry by its place.
NAME_ENTRIES = f"[...{LIST}.children].forEach((entry, place) => {{ entry.{NAME} = place; }})"

# The names of the entries in the order of the strip, null for one that came after NAME_ENTRIES.
NAMES = f"[...{LIST}.children].map(entry => entry.{NAME} ?? null)"

# The kinds of the entries in the order of the strip.
KINDS = f"""[...{LIST}.children].map(entry =>
    entry.querySelector('.tab') !== null ? 'tab' : entry.querySelector('.undo') !== null ? 'undo' : 'plus')"""

# The kinds of the entries while no tab is closed.
ALL_TABS = ["tab"] * (ADDED_TABS + 1) + ["plus"]

# The place of the selected tab among the entries.
SELECTED = f"[...{LIST}.children].findIndex(entry => entry.querySelector('[aria-selected=\"true\"]') !== null)"

# The places of the entries whose tab or button does not take a press at the top of the row.
OUT_OF_REACH = f"""[...{LIST}.children].flatMap((entry, place) => {{
    const {{ x, y, width }} = entry.getBoundingClientRect();
    const hit = document.elementFromPoint(x + width / 2, y + {TOP_INSET});
    return entry.querySelector('button').contains(hit) ? [] : [place];
}})"""

# The width of the line at the top of each tab.
TOP_LINES = f"[...{LIST}.querySelectorAll('.tab')].map(tab => getComputedStyle(tab).borderTopWidth)"

# The size of the picture that the app icon draws, or zeros while it is not loaded.
ICON_PICTURE = "(icon => [icon.naturalWidth, icon.naturalHeight])(document.querySelector('.app-icon'))"

# The parts that the page draws for the window of a desktop app.
WINDOW_PARTS = "[...document.querySelectorAll('.window-buttons, .move-area')]"

# Marks the window with the kind of its buttons, as App.tsx does, and gives it the room behind them, the move area and,
# for the kind Drawn, the three buttons, as WindowControls.tsx does. The system shows those of the kind System.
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

    if (owner.querySelector('.window-button-room') === null) {{
        add(owner, 'window-button-room');
    }}

    if (kind === 'Drawn') {{
        const buttons = add(owner, 'window-buttons');
        [1, 2, 3].forEach(() => {{ add(buttons, 'window-button'); }});
    }}

    add(owner, 'move-area');
}})"""

# Whether no control of the page has the focus.
NOTHING_FOCUSED = "document.activeElement === document.body"

# The first X of the strip, and whether the search box of the page that shows has the focus.
NEXT_CLOSE = f"{LIST}.querySelector('.close-tab')"
SEARCH_BOX_FOCUSED = f"document.activeElement === {SEARCH_BOX}"

# The first Undo item, whether it lies under the pointer, and the numbers of its text color and of its background.
UNDO_ITEM = f"{LIST}.querySelector('.undo')"
UNDO_HOVERED = f"{UNDO_ITEM}.matches(':hover')"
UNDO_COLORS = f"""(({{ color, backgroundColor }}) => [color, backgroundColor]
    .map(text => text.match(/[0-9.]+/g).map(Number)))(getComputedStyle({UNDO_ITEM}))"""

# The least contrast between a text and its background, by WCAG 2.2 at the level AA.
LEAST_CONTRAST = 4.5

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


# The X of the tab at the place among the entries.
def close_button(place):
    return f"{LIST}.children[{place}]?.querySelector('.close-tab')"


# The layout of the page now.
def layout_of(page):
    read = page.value(LAYOUT)
    areas = {name: Rectangle(*read[name]) for name in ("strip", "icon", "end", "controls", "page")}
    counts = {name: read[name] for name in ("scrolling", "tooltips", "bare_tabs")}
    lists = {name: [Rectangle(*area) for area in read[name]] for name in ("entries", "window_parts")}
    return StripLayout(**areas, **lists, **counts)


# Runs every check of the strip on the page once the app runs.
def check_strip(page, results):
    wait_for_start(page)
    page.set_size(NARROW)
    one_row = layout_of(page)
    check_first_row(page, one_row, results)
    page.value(ADD_TABS)
    page.wait_for(f"{LIST}.children.length", ADDED_TABS + 2)
    page.value(NAME_ENTRIES)
    check_rows(page, one_row, results)
    check_undo_item(page, results)
    check_top_edge(page, results)
    check_double_click_on_close(page, results)
    check_contrast_theme(page, results)
    check_finger(page, results)
    check_drag_across_rows(page, results)
    check_lost_capture(page, results)
    check_desktop_window(page, results)
    check_added_and_closed_tabs(page, results)
    check_focus_after_close(page, results)
    check_focus_in_page(page, results)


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
    page.click(layout.entries[0].center)
    selected = page.waits_for(SELECTED, 0)
    clicked = layout_of(page)
    results.check("Nothing between the tabs and the page", selected and one_row.is_page_next and clicked.is_page_next,
        f"under one row at {one_row.strip} the page is at {one_row.page}, and after a click on the first tab, entry "
        f"{page.value(SELECTED)} is selected and the page at {clicked.page} under the rows at {clicked.strip}")


# Checks that the entries stay in their order over the rows with an Undo item among them, that nothing shows a tooltip,
# and that the tab comes back to its place.
def check_undo_item(page, results):
    page.value(f"{LIST}.children[2].querySelector('.close-tab').click()")
    kinds = ["tab"] * 2 + ["undo"] + ["tab"] * (ADDED_TABS - 2) + ["plus"]
    closed = page.waits_for(KINDS, kinds)
    layout = layout_of(page)
    results.check("An Undo item keeps its place over the rows", closed and len(layout.rows) > 1 and layout.is_in_order
        and layout.is_whole, f"the entries are {page.value(KINDS)} in the layout {layout}")
    results.check("Nothing shows a tooltip", layout.tooltips == 0, f"{layout.tooltips} elements have one")
    check_undo_contrast(page, layout.entries[2].center, results)
    page.value(f"{LIST}.querySelector('.undo').click()")
    page.wait_for(KINDS, ALL_TABS)
    page.value(NAME_ENTRIES)


# Checks that the text of the Undo item, whose middle is the point, is readable on its background under the pointer.
def check_undo_contrast(page, point, results):
    page.hover(point)
    hovered = page.waits_for(UNDO_HOVERED, True)
    colors = page.value(UNDO_COLORS)
    contrast = contrast_of(*colors)
    results.check("The text of an Undo item under the pointer", hovered and contrast >= LEAST_CONTRAST,
        f"the item {'is' if hovered else 'is not'} under the pointer, and the contrast of {colors} is {contrast:.2f}, "
        f"expected at least {LEAST_CONTRAST}")


# The contrast between two opaque colors of red, green and blue from 0 to 255, as WCAG 2.2 defines it.
def contrast_of(first, second):
    darker, lighter = sorted((luminance_of(first), luminance_of(second)))
    return (lighter + 0.05) / (darker + 0.05)


# The relative luminance of the color, as WCAG 2.2 defines it.
def luminance_of(color):
    parts = [part / 255 for part in color]
    red, green, blue = [part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


# Checks that each tab and button takes a press at the top of its row, that such a press selects a tab, and that a drag
# along the top of the row moves one and brings it back.
def check_top_edge(page, results):
    first, second = layout_of(page).entries[:2]
    missed = page.value(OUT_OF_REACH)
    page.click(top_point(first, 0.5))
    selected = page.waits_for(SELECTED, 0)
    results.check("The tabs reach the top edge", not missed and selected,
        f"the entries {missed} take no press there, and after one above the first tab, entry {page.value(SELECTED)} is "
        "selected")
    page.press(top_point(second, 0.5))
    page.drag(top_point(first, BEFORE_THE_MIDDLE))
    moved = check_names(page, [1, 0, *range(2, ADDED_TABS + 2)])
    page.drag(top_point(second, PAST_THE_MIDDLE))
    page.release(top_point(second, PAST_THE_MIDDLE))
    results.check("A drag along the top edge moves a tab", moved and check_names(page, list(range(ADDED_TABS + 2))),
        f"the tab {'moved' if moved else 'did not move'}, and the entries are then {page.value(NAMES)}")


# Checks that a double click on the X of the first tab closes it and leaves the tab that then lies under the pointer
# alone, and that single clicks on the X of two neighbors close both. Brings the tabs back.
def check_double_click_on_close(page, results):
    page.value(f"{LIST}.children[2].querySelector('.tab').click()")
    page.wait_for(SELECTED, 2)
    point = page.area_of(close_button(0)).center
    page.click(point)
    below = page.value(f"{LIST}.children[1].contains(document.elementFromPoint({point.left}, {point.top}))")
    page.click(point, clicks=2)
    time.sleep(SETTLE_SECONDS)
    kinds, selected = page.value(KINDS), page.value(SELECTED)
    results.check("A double click on an X closes one tab", below and selected == 2
        and kinds == ["undo"] + ["tab"] * ADDED_TABS + ["plus"],
        f"the second press was {'on' if below else 'not on'} the next tab, entry {selected} is selected, and the "
        f"entries are {kinds}")

    for place in (3, 4):
        page.click_element(close_button(place))

    kinds = ["undo"] + ["tab"] * 2 + ["undo"] * 2 + ["tab"] * (ADDED_TABS - 4) + ["plus"]
    results.check("Two clicks on two X close two tabs", page.waits_for(KINDS, kinds),
        f"the entries are {page.value(KINDS)}")
    page.value(f"{LIST}.querySelectorAll('.undo').forEach(item => {{ item.click(); }})")
    page.wait_for(KINDS, ALL_TABS)
    page.value(NAME_ENTRIES)


# Checks that the selected tab alone has a line at its top in a contrast theme, which draws no shadow and no background
# of the page.
def check_contrast_theme(page, results):
    page.emulate_contrast_theme(True)
    page.save_screenshot("Contrast-theme")
    lines, selected = page.value(TOP_LINES), page.value(SELECTED)
    page.emulate_contrast_theme(False)
    marked = [place for place, line in enumerate(lines) if line != "0px"]
    results.check("A contrast theme marks the selected tab", marked == [selected],
        f"entry {selected} is selected, and the lines at the top of the tabs are {lines} wide")


# Checks that a finger hits the X right beside it too, and that the mouse there hits the tab.
def check_finger(page, results):
    middle = page.area_of(close_button(0)).center
    hit = f"document.elementFromPoint({middle.left - FINGER_REACH}, {middle.top}).closest('button').className"
    by_mouse = page.value(hit)
    page.send("Emulation.setTouchEmulationEnabled", {"enabled": True})
    is_touch = page.value("matchMedia('(any-pointer: coarse)').matches")
    by_finger = page.value(hit)
    page.send("Emulation.setTouchEmulationEnabled", {"enabled": False})
    results.check("A finger hits the X beside it too", is_touch and (by_mouse, by_finger) == ("tab", "close-tab"),
        f"{FINGER_REACH} pixels beside the middle of the X the mouse hits {by_mouse!r} and a finger {by_finger!r}, "
        f"with a screen for {'fingers' if is_touch else 'the mouse alone'}")


# Checks that a drag of the last tab, in a later row, onto the left half of the first one makes it the first, and that a
# drag from there onto the plus makes it the last, with the plus after it and the same elements all along.
def check_drag_across_rows(page, results):
    layout = layout_of(page)
    last = ADDED_TABS
    start = halfway_down(layout.entries[0], BEFORE_THE_MIDDLE)
    page.press(layout.entries[last].center)
    page.drag(start)
    first = check_names(page, [last, *range(last), last + 1])
    page.release(start)
    results.check("A drag moves a tab across rows", first and layout.entries[last].top >= bottom(layout.entries[0]),
        f"the entries are {page.value(NAMES)}, and the dragged tab came from {layout.entries[last]}")
    moved = layout_of(page)
    results.check("The app icon and the controls keep their places", moved.ends == layout.ends,
        f"the ends were at {layout.ends} and are at {moved.ends}")
    page.press(moved.entries[0].center)
    page.drag(moved.entries[-1].center)
    page.release(moved.entries[-1].center)
    results.check("A drag onto the plus makes a tab the last", check_names(page, list(range(last + 2))),
        f"the entries are {page.value(NAMES)}")


# Checks that a drag whose strip loses the capture of the pointer moves no tab, with the button still down.
def check_lost_capture(page, results):
    layout = layout_of(page)
    page.value(f"{LIST}.addEventListener('gotpointercapture', event => {{ "
        "globalThis.browserCheckPointer = event.pointerId; }, { once: true })")
    page.press(layout.entries[1].center)
    page.drag(halfway_down(layout.entries[1], PAST_THE_MIDDLE))
    page.drag(halfway_down(layout.entries[1], A_LITTLE_BACK))
    captured = page.value(f"{LIST}.hasPointerCapture(globalThis.browserCheckPointer ?? -1)")

    if captured:
        page.value(f"{LIST}.releasePointerCapture(globalThis.browserCheckPointer)")

    end = halfway_down(layout.entries[2], PAST_THE_MIDDLE)
    page.drag(halfway_down(layout.entries[0], BEFORE_THE_MIDDLE))
    page.drag(end)
    time.sleep(SETTLE_SECONDS)
    names = page.value(NAMES)
    page.release(end)
    results.check("A lost capture ends the drag", captured and names == list(range(ADDED_TABS + 2)),
        f"the strip {'had' if captured else 'did not have'} the capture, and the entries are then {names}")


# Checks the strip of a desktop window with the buttons of the system at its left, as on macOS, and with those that the
# page draws at its right: the buttons and the move area fill the room at that side alone, the ends of the first row sit
# beside it, a narrow window cuts no tab and covers no end, and the later rows use the whole width.
def check_desktop_window(page, results):
    for kind, is_left in (("System", True), ("Drawn", False)):
        page.value(f"{SHOW_WINDOW}('{kind}')")
        page.set_size()
        wide = layout_of(page)
        first, second = wide.window_areas
        room = first.width + second.width
        rooms = (room, 0) if is_left else (0, room)
        filled = (min(first.width, second.width) > 0 and first.left == (0 if is_left else PAGE_WIDTH - room)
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
        page.set_size(width)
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
    page.value(CLICK_PLUS)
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
    first = close_button(0)
    page.emulate_focus()
    page.value(f"{first}.focus({{ focusVisible: true }})")
    focused = page.value(f"{first}.matches(':focus-visible')")
    page.click_element(first)
    closed = page.waits_for(f"{KINDS}[0]", "undo")
    left = page.value(NOTHING_FOCUSED)
    results.check("A close by the mouse gives the focus to no other control", focused and closed and left,
        f"the X {'had' if focused else 'did not have'} the focus, the entries are {page.value(KINDS)}, and "
        f"{'no control' if left else 'another control'} has the focus then")


# Checks that the search box of the page keeps the focus while the mouse clicks the selected tab, drags it to the left
# and closes another tab by its X.
def check_focus_in_page(page, results):
    page.value(f"{SEARCH_BOX}.focus()")
    selected = page.value(SELECTED)
    entries = layout_of(page).entries
    page.click(entries[selected].center)
    clicked = page.value(SEARCH_BOX_FOCUSED)
    end = halfway_down(entries[selected - 1], BEFORE_THE_MIDDLE)
    page.press(entries[selected].center)
    page.drag(end)
    page.release(end)
    moved = page.waits_for(SELECTED, selected - 1)
    dragged = page.value(SEARCH_BOX_FOCUSED)
    count = page.value(KINDS).count("tab")
    page.click_element(NEXT_CLOSE)
    closed = page.waits_for(f"{LIST}.querySelectorAll('.tab').length", count - 1)
    left = page.value(SEARCH_BOX_FOCUSED)
    results.check("The mouse in the strip leaves the focus in the page", clicked and moved and dragged and closed
        and left, f"the search box has the focus after a click on the selected tab: {clicked}, after its drag: "
        f"{dragged}, after the close of another tab: {left}. The drag moved the tab: {moved}, the X closed one: "
        f"{closed}")


# Whether the entries get the names in this order.
def check_names(page, names):
    return page.waits_for(NAMES, names)


# The point at the fraction of the width of the area, halfway down.
def halfway_down(area, across):
    return point_in(area, across, 0.5)


# The point at the fraction of the width of the entry, TOP_INSET below its top.
def top_point(entry, across):
    return Point(point_in(entry, across, 0).left, entry.top + TOP_INSET)
