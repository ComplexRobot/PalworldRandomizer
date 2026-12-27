# The checks of the strips of two hidden panels in a real browser, for browser_subpath.py. The panels stand one above
# the other beside the main part, side by side above it, and one beside it with the other below both. In each
# arrangement, every strip takes the whole side and shows its whole title: in the least window of the desktop app at
# both text sizes, and in a docked page, also when it is as low as a docked page can be.
import json
from collections.abc import Callable
from dataclasses import dataclass

from browser_app import MENU, PLUS, SHOWN_PAGE, wait_for_start
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_docked_tabs import DOCK_BOTTOM, FIRST_SIZE, NEXT_DRAWN, UNDOCK, click_row, open_by_mouse
from browser_menu import tab_at
from browser_panel_parts import ABOVE, LEAST_HEIGHT, MAIN, PART_FAULTS, RIGHT, hide_button, room_of, strip_of
from browser_panels import open_page
from browser_text_size import CUT_TEXTS, LARGE, STANDARD
from desktop.least_window import LEAST_SIZE

# The row of the menu of a tab that docks its page above the others, where a border takes a part of its height.
DOCK_TOP = "Dock top"

# A window in which the docked page has the least height of a part, in CSS pixels.
LOW_WINDOW = (1000, 460)


# An arrangement of the panels: its name, the moves that lead to it from the one before, each as the title of a panel
# and the row of its menu, and the function that gives the areas of the parts in a page while both panels are hidden.
@dataclass(frozen=True)
class Layout:
    name: str
    moves: tuple[tuple[str, str], ...]
    areas: Callable


# The areas while the panels stand one above the other at the right of the main part.
def beside_main(room):
    left = room.width - 2 * room.strip
    return {MAIN: [0, 0, left, room.height], f"Upright strip {ABOVE}": [left, 0, room.strip, room.height],
        f"Upright strip {RIGHT}": [left + room.strip, 0, room.strip, room.height]}


# The areas while the panels stand side by side above the main part.
def above_main(room):
    top = 2 * room.strip
    return {f"Low strip {ABOVE}": [0, 0, room.width, room.strip],
        f"Low strip {RIGHT}": [0, room.strip, room.width, room.strip], MAIN: [0, top, room.width, room.height - top]}


# The areas while one panel stands at the left of the main part and the other below both.
def around_main(room):
    width, height = room.width - room.strip, room.height - room.strip
    return {f"Upright strip {ABOVE}": [0, 0, room.strip, height], MAIN: [room.strip, 0, width, height],
        f"Low strip {RIGHT}": [0, height, room.width, room.strip]}


LAYOUTS = (
    Layout("beside the main part", ((ABOVE, f"Above {RIGHT}"),), beside_main),
    Layout("above the main part", ((ABOVE, "Top edge"), (RIGHT, f"Right of {ABOVE}")), above_main),
    Layout("around the main part", ((RIGHT, "Bottom edge"), (ABOVE, "Left of the main part")), around_main),
)


# Moves the panel to the place of the row in the menu of its header.
def move_panel(page, title, text):
    button = f"{SHOWN_PAGE}.querySelector({json.dumps(f'[aria-label="Move {title}"]')})"
    page.click_element(button)
    page.click_element(f"[...{MENU}?.querySelectorAll('[role=\"menuitemradio\"]') ?? []]"
        f".find(row => row.lastChild.textContent === {json.dumps(text)})")
    page.wait_for(f"{MENU} === null", True)


# Checks that the page shows the main part and the two strips in their areas, and that no title is cut. The page first
# follows a new size of the window.
def check_strips(page, results, layout, state):
    page.value(NEXT_DRAWN)
    areas = json.dumps(layout.areas(room_of(page)))
    results.check_value(page, f"Strips {layout.name} {state}", f"{PART_FAULTS}({areas})", [])
    results.check_value(page, f"Titles of the strips {layout.name} {state}", CUT_TEXTS, [])
    page.save_screenshot(f"Strips-{layout.name}-{state}".replace(" ", "-"))


# Checks the strips in the page docked at the bottom of the first window of the desktop app, and docked at the top of a
# low window, where the page has the least height.
def check_docked_page(page, results, layout):
    open_by_mouse(page)
    click_row(page, DOCK_BOTTOM)
    page.set_size(*FIRST_SIZE)
    check_strips(page, results, layout, "in a docked page")
    page.set_size()
    open_by_mouse(page)
    click_row(page, DOCK_TOP)
    page.set_size(*LOW_WINDOW)
    page.wait_for(f"{SHOWN_PAGE}.clientHeight <= {LEAST_HEIGHT * STANDARD}", True)
    check_strips(page, results, layout, "in a docked page of the least height")
    page.set_size()
    open_by_mouse(page)
    click_row(page, UNDOCK)
    check_strips(page, results, layout, "in a page that is no longer docked")


# Checks the strips in the least window of the desktop app at both text sizes. In the end the page is wide again.
def check_least_window(page, results, layout):
    page.set_size(*LEAST_SIZE)
    check_strips(page, results, layout, "in the least window")
    page.set_text_size(LARGE)
    check_strips(page, results, layout, "in the least window with large text")
    page.set_text_size(STANDARD)
    page.set_size()
    check_strips(page, results, layout, "in a window that grew")


# Runs every check of this file on the page once the app runs. The first tab has the page with the panels.
def check_own_strips(page, results):
    wait_for_start(page)
    page.emulate_focus()
    open_page(page, page.click_element)
    page.click_element(PLUS)
    page.click_element(tab_at(0))
    show_window(page, DRAWN_BUTTONS)

    for layout in LAYOUTS:
        for title, text in layout.moves:
            move_panel(page, title, text)

        for title in (ABOVE, RIGHT):
            page.click_element(hide_button(title))

        check_strips(page, results, layout, "in a wide window")
        check_docked_page(page, results, layout)
        check_least_window(page, results, layout)

        for title in (ABOVE, RIGHT):
            page.click_element(strip_of(title))
            page.wait_for(f"{hide_button(title)}.checkVisibility({{ visibilityProperty: true }})", True)
