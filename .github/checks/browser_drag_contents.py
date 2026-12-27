# The checks that a page keeps what the user did in it while a drag docks its tab, moves it to another edge and brings
# it back, by the mouse and by a finger, for browser_subpath.py. The contents of the page are those of
# browser_kept_contents.py.
from itertools import product

from browser_docked_contents import PAGE_DOWN, SCROLLED
from browser_docked_tabs import BOX_OF, is_focused, prepare
from browser_kept_contents import check_used, fill_page, leave_app
from browser_menu import tab_at
from browser_tab_drag import EDGES, Finger, Mouse, drop
from desktop.least_window import LEAST_SIZE


# Checks the contents of the first page after each drag of its tab. In the least window of the desktop app, which shows
# the page alone, the page itself is scrolled too.
def check_drags(contents, page, results):
    page.click_element(tab_at(0))
    page.wait_for(is_focused(f"{BOX_OF}({tab_at(0)})"), True)
    fill_page(contents, page)
    hands = (Mouse(page), Finger(page))

    for hand, edge in product(hands, (*EDGES, None)):
        drop(page, hand, 0, edge)
        check_used(contents, results, f"Contents of a page whose tab {hand.name} drags to {edge or 'the middle'}")

    page.set_size(*LEAST_SIZE)
    page.value(f"{PAGE_DOWN} = {SCROLLED}")

    for hand, edge in product(hands, ("Left", None)):
        name = f"a page whose tab {hand.name} drags to {edge or 'the middle'} in a small window"
        drop(page, hand, 0, edge)
        check_used(contents, results, f"Contents of {name}")
        results.check_value(page, f"Scroll position of {name}", PAGE_DOWN, SCROLLED)


# Runs every check of this file on the page once the app runs.
def check_dragged_contents(contents, page, results):
    try:
        prepare(page)
        check_drags(contents, page, results)
    finally:
        page.save_screenshot("Dragged-contents")
        leave_app(page)
