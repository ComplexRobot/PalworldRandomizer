# The checks that a page keeps what the user did in it while tabs dock, move to another edge, close and come back, for
# browser_subpath.py. The contents of the page are those of browser_kept_contents.py.
from browser_app import MENU
from browser_docked_tabs import (BOX_OF, DOCK_BOTTOM, DOCK_LEFT, PAGE_OF, TABS, UNDOCK, click_row, is_focused,
    open_by_mouse, prepare, shown)
from browser_kept_contents import check_used, fill_page
from browser_menu import tab_at
from cases.page_cases import CONTENTS
from desktop.least_window import LEAST_SIZE

# The row that closes a tab.
CLOSE_TAB = "Close tab"

# The address of a page that is not the app.
EMPTY_PAGE = "about:blank"

# How far the page of the first tab is scrolled down, and how far the check scrolls it, in CSS pixels.
PAGE_DOWN = f"{PAGE_OF}({tab_at(0)}).scrollTop"
SCROLLED = 40


# Picks the row of the name in the menu of the tab at the place, and waits until the menu is closed.
def pick(page, place, name):
    open_by_mouse(page, place)
    click_row(page, name)
    page.wait_for(f"{MENU} === null", True)


# Checks that the first page keeps its contents and its place in the least window of the desktop app, which shows it
# only while its tab is selected, and in the window that grows again.
def check_small_window(contents, page, results):
    pick(page, 0, DOCK_LEFT)
    page.set_size(*LEAST_SIZE)
    page.value(f"{PAGE_DOWN} = {SCROLLED}")
    check_used(contents, results, "Contents of a docked page in a small window")
    page.click_element(shown(page, tab_at(1)))
    hidden = contents.read(CONTENTS)
    results.check("Docked page hidden in a small window", not hidden.shown, f"the contents are {hidden}")
    page.click_element(shown(page, tab_at(0)))
    check_used(contents, results, "Contents of a docked page that a small window shows again")
    pick(page, 0, UNDOCK)
    check_used(contents, results, "Contents of a page that came back in a small window")
    results.check_value(page, "Scroll position of a page around its docking in a small window", PAGE_DOWN, SCROLLED)
    pick(page, 0, DOCK_LEFT)
    page.set_size()
    check_used(contents, results, "Contents of a docked page in a window that grew")


# Checks the contents of the first page in a wide window and in a small one.
def check_contents(contents, page, results):
    page.click_element(tab_at(0))
    page.wait_for(is_focused(f"{BOX_OF}({tab_at(0)})"), True)
    fill_page(contents, page)

    for place, row, name in ((0, DOCK_LEFT, "Contents of a page that docked"),
        (0, DOCK_BOTTOM, "Contents of a docked page at another edge"),
        (TABS - 1, DOCK_LEFT, "Contents of a page after another one docked"),
        (TABS - 1, CLOSE_TAB, "Contents of a page after another one closed"),
        (0, UNDOCK, "Contents of a page back in the middle")):
        pick(page, place, row)
        check_used(contents, results, name)

    check_small_window(contents, page, results)


# Runs every check of this file on the page once the app runs. In the end the page leaves the app, because the next case
# with contents needs the only page that carries out the orders of the server.
def check_docked_contents(contents, page, results):
    try:
        prepare(page)
        check_contents(contents, page, results)
    finally:
        page.save_screenshot("Docked-contents")
        page.send("Page.navigate", {"url": EMPTY_PAGE})
        page.wait_for("location.href", EMPTY_PAGE)
