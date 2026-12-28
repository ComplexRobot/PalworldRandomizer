# The checks that a page keeps what the user did in it while a drag docks its tab, moves it to another edge and brings
# it back, by the mouse and by a finger, for browser_subpath.py. The contents of the New Tab page are those of
# browser_kept_contents.py, and those of a page with panels are the ones of browser_panel_parts.py.
from itertools import product

from browser_docked_contents import PAGE_DOWN, SCROLLED, fill_first_page
from browser_docked_parts import prepare
from browser_edge import Edge
from browser_finger import SIDEWAYS, Finger
from browser_kept_contents import check_used, leave_app
from browser_menu import tab_at
from browser_mouse import Mouse
from browser_panel_parts import ABOVE_PLACE, MAIN_PLACE, RIGHT_PLACE, check_kept, open_page, use_parts
from browser_tab_drops import EVERY_PLACE, drop_first_tab, place_name
from desktop.least_window import LEAST_SIZE


# Checks the contents of the first page after each drag of its tab. In the least window of the desktop app, which shows
# the page alone, the page itself is scrolled too.
def check_drags(contents, page, results):
    fill_first_page(contents, page)
    hands = (Mouse(page), Finger(page, SIDEWAYS))

    for hand, edge in product(hands, EVERY_PLACE):
        drop_first_tab(page, hand, edge)
        check_used(contents, results, f"Contents of a page whose tab {hand.name} drags to {place_name(edge)}")

    page.set_size(*LEAST_SIZE)
    page.value(f"{PAGE_DOWN} = {SCROLLED}")

    for hand, edge in product(hands, (Edge.LEFT, None)):
        name = f"a page whose tab {hand.name} drags to {place_name(edge)} in a small window"
        drop_first_tab(page, hand, edge)
        check_used(contents, results, f"Contents of {name}")
        results.check_value(page, f"Scroll position of {name}", PAGE_DOWN, SCROLLED)


# Runs every check of this file on the page once the app runs.
def check_dragged_contents(contents, page, results):
    try:
        prepare(page)
        check_drags(contents, page, results)
    finally:
        leave_app(page, "Dragged-contents")


# Checks that the main part and both panels of the first page keep their typed text, their marked text and their scroll
# positions while a drag docks its tab and another one brings it back to the middle.
def check_dragged_parts(page, results):
    prepare(page)
    page.click_element(tab_at(0))
    open_page(page, page.click_element)
    use_parts(page, (ABOVE_PLACE, MAIN_PLACE, RIGHT_PLACE))
    check_kept(page, results, "before the tab of the page docks")

    for edge in (Edge.LEFT, None):
        drop_first_tab(page, Mouse(page), edge)
        check_kept(page, results, f"after a drag of the tab of the page to {place_name(edge)}")

    page.save_screenshot("Dragged-parts")
