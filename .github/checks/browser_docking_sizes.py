# The checks that an arrangement survives a small window and large text, for browser_subpath.py, on a page with three
# tabs. The user moves one panel of the first page, hides the other one, docks two tabs and moves the borders. The
# window then gets as small as the desktop app allows, and the text grows to 200 percent. The user still reaches each
# page and each panel. Once both are back at their former sizes, each part stands where it stood, with its contents.
from browser_app import SHOWN_PAGE, check_near
from browser_border_parts import ALL_BORDERS, PLACES, move_border
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_docked_parts import DOCK_BOTTOM, DOCKS, PAGE_BORDERS, TABS, WHOLE, pick, prepare, use_last_tab
from browser_docking_together import (LAST_CONTENTS, MAIN_CONTENTS, PANEL_CONTENTS, WINDOW_SIZE, check_contents,
    dock_first_page)
from browser_edge import Edge
from browser_kept_contents import check_used, leave_app, text_box
from browser_menu import tab_at
from browser_moved_borders import border_after, drag_panel
from browser_page import AREA_IN_REACH, shown
from browser_panel_parts import ABOVE, MAIN, RIGHT, hide_button, open_by_strip, strip_of
from browser_panel_places import LEFT_SIDE, check_stands
from browser_text_size import LARGE, STANDARD
from desktop.least_window import LEAST_SIZE

# For each tab, the edge at which it is docked, the place of its page, and whether it is the selected one.
TAB_PLACES = f"{DOCKS}.map(([edge, place, isSelected]) => [edge, place, isSelected])"

# The edge of each tab.
EDGES = (Edge.LEFT, Edge.BOTTOM, None)


# Moves the results beside the main part, hides the status, docks the second tab at the bottom edge and moves the
# border in the docked page and both between the pages. The last tab is in use in the end.
def arrange(page, results):
    drag_panel(page, LEFT_SIDE)
    check_stands(page, results, "Panel moved before the window shrinks", MAIN, Edge.LEFT)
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
    check_reached(page, results, name, f"{text_box(name)}.parentElement")
    check_used(contents, results, f"{name} unchanged in the small window", name, None)


# Selects the tab at the place, and checks that the small window shows its page alone.
def select_alone(page, results, place):
    page.click_element(shown(page, tab_at(place)))
    results.check_value(page, f"Page of tab {place + 1} in the small window", TAB_PLACES,
        [[edge, WHOLE if tab == place else None, tab == place] for tab, edge in enumerate(EDGES)])


# Opens the panel with the title by its strip in the small window, and checks that the user reaches it.
def open_panel(page, results, title):
    open_by_strip(page, title)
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
        check_near(page, results, "Parts after a small window and large text", PLACES, places)
        results.check_value(page, "Tabs after a small window and large text", TAB_PLACES, tabs)
        check_contents(contents, results, "after a small window and large text")
    finally:
        leave_app(page, "Docking-sizes-after")
