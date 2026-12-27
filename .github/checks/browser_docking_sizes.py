# The checks that an arrangement survives a small window and large text, for browser_subpath.py, on a page with three
# tabs. The user moves one panel of the first page, hides the other one, docks two tabs and moves the borders. The
# window then gets as small as the desktop app allows, and the text grows to 200 percent. The user still reaches each
# page and each panel. Once both are back at their former sizes, each part stands where it stood, with its contents.
from dataclasses import replace

from browser_app import SHOWN_PAGE
from browser_borders import DISTANCE, all_near, drag_border
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_docked_contents import pick
from browser_docked_tabs import DOCK_BOTTOM, DOCKS, NEXT_DRAWN, PAGE_BORDERS, TABS, WHOLE, prepare, shown, use_last_tab
from browser_docking_together import (ALL_BORDERS, BORDER_PLACES, FIRST_PAGE_PLACES, LAST_PAGE_PLACES, USED,
    WINDOW_SIZE, check_contents, dock_first_page)
from browser_kept_contents import leave_app
from browser_menu import tab_at
from browser_moved_borders import border_after, drag_panel
from browser_page import AREA_IN_REACH
from browser_panel_moves import check_stands
from browser_panel_parts import ABOVE, MAIN, RIGHT, hide_button, strip_of
from browser_panels import click_in_view
from browser_text_size import LARGE, STANDARD
from desktop.least_window import LEAST_SIZE

# The contents in the panel that moves, in the main part beside it and in the page of the last tab.
PANEL_CONTENTS, MAIN_CONTENTS = FIRST_PAGE_PLACES
LAST_CONTENTS, = LAST_PAGE_PLACES

# The left, the top, the width and the height of each page, each part of the pages and each border, all 0 for one that
# does not show.
PLACES = """[...document.querySelectorAll('.page-place, [data-part], .docked-border')]
    .map(part => part.checkVisibility({ visibilityProperty: true }) ? part.getBoundingClientRect() : new DOMRect())
    .flatMap(({ left, top, width, height }) => [left, top, width, height])"""

# For each tab, the edge at which it is docked, the place of its page, and whether it is the selected one.
TAB_PLACES = f"{DOCKS}.map(([edge, place, isSelected]) => [edge, place, isSelected])"

# The edge of each tab.
EDGES = ("Left", "Bottom", None)


# Drags the border, right and up, and waits until one of the borders moved.
def move_border(page, border):
    places = page.value(BORDER_PLACES)
    page.value(NEXT_DRAWN)
    page.release(drag_border(page, border, DISTANCE, -DISTANCE))
    page.wait_for(all_near(BORDER_PLACES, places), False)


# Moves the results beside the main part, hides the status, docks the second tab beside the first one and moves the
# border in the docked page and both between the pages. The last tab is in use in the end.
def arrange(page, results):
    drag_panel(page, 0.15, 0.5)
    check_stands(page, results, "Panel moved before the window shrinks", MAIN, "Left")
    page.click_element(hide_button(ABOVE))
    page.area_of(strip_of(ABOVE))
    pick(page, 1, DOCK_BOTTOM)
    use_last_tab(page)
    results.check_value(page, "Borders before the window shrinks", f"{ALL_BORDERS}.length", 3)

    for border in (border_after(RIGHT), f"{PAGE_BORDERS}[0]", f"{PAGE_BORDERS}[1]"):
        move_border(page, border)

    use_last_tab(page)
    page.save_screenshot("Docking-sizes-before")


# Checks that the user reaches the element, once the page has scrolled to it, by the name in the small window.
def check_reached(page, results, name, element):
    results.check_value(page, f"{name} in the small window", f"{AREA_IN_REACH}({shown(page, element)}) !== null", True)


# Checks that the user reaches the contents in the small window, as they were left.
def check_reached_contents(contents, page, results, name):
    check_reached(page, results, name, f"document.querySelector('[aria-label=\"{name}\"]').parentElement")
    found = replace(contents.read(name), focused="")
    results.check(f"{name} unchanged in the small window", found == USED, f"the contents are {found}, expected {USED}")


# Selects the tab at the place, and checks that the small window shows its page alone.
def select_alone(page, results, place):
    page.click_element(shown(page, tab_at(place)))
    results.check_value(page, f"Page of tab {place + 1} in the small window", TAB_PLACES,
        [[edge, WHOLE if tab == place else None, tab == place] for tab, edge in enumerate(EDGES)])


# Opens the panel with the title by its strip in the small window, and checks that the user reaches it.
def open_panel(page, results, title):
    click_in_view(page, strip_of(title))
    page.wait_for(f"{hide_button(title)}.checkVisibility({{ visibilityProperty: true }})", True)
    check_reached(page, results, f"Panel {title}", hide_button(title))


# Brings each page and each panel into view in the small window. A panel is still open over its page in the end.
def check_small_window(contents, page, results):
    select_alone(page, results, TABS - 1)
    check_reached_contents(contents, page, results, LAST_CONTENTS)
    select_alone(page, results, 1)
    check_reached(page, results, "Search box of a docked page", f"{SHOWN_PAGE}.querySelector('.search-box')")
    select_alone(page, results, 0)
    check_reached_contents(contents, page, results, MAIN_CONTENTS)
    open_panel(page, results, ABOVE)
    open_panel(page, results, RIGHT)
    check_reached_contents(contents, page, results, PANEL_CONTENTS)
    page.save_screenshot("Docking-sizes-small")


# Runs every check of this file on the page once the app runs.
def check_docking_sizes(contents, page, results):
    try:
        prepare(page)
        show_window(page, DRAWN_BUTTONS)
        page.set_size(*WINDOW_SIZE)
        dock_first_page(contents, page)
        arrange(page, results)
        places, tabs = page.value(PLACES), page.value(TAB_PLACES)
        page.set_size(*LEAST_SIZE)
        page.set_text_size(LARGE)
        check_small_window(contents, page, results)
        page.set_text_size(STANDARD)
        page.set_size(*WINDOW_SIZE)
        use_last_tab(page)
        results.check("Parts after a small window and large text", page.waits_for(all_near(PLACES, places), True),
            f"the parts are at {page.value(PLACES)}, expected {places}")
        results.check_value(page, "Tabs after a small window and large text", TAB_PLACES, tabs)
        check_contents(contents, results, "after a small window and large text")
    finally:
        page.save_screenshot("Docking-sizes-after")
        leave_app(page)
