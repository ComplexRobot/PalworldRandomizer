# The checks that two pages keep what the user did in them while the border between them moves, for browser_subpath.py.
# The first tab docks at the left with the contents of browser_kept_contents.py, and the last one shows the New Tab page
# with a text in its search box. Both pages are scrolled down.
from dataclasses import replace

from browser_borders import DISTANCE, KEY_STEP
from browser_docked_contents import PAGE_DOWN, SCROLLED, pick
from browser_docked_tabs import BOX_OF, DOCK_LEFT, PAGE_OF, TABS, is_focused, prepare, use_last_tab
from browser_kept_contents import USED, fill_page, leave_app
from browser_menu import tab_at
from browser_page import PAGE_WIDTH, SHIFT
from browser_page_borders import BORDER, SIDES, check_sides, drag_drawn_border, moved
from cases.new_tab_page import NEW_TAB
from cases.page_cases import CONTENTS

# A height of the window at which each page is higher than its place, in CSS pixels.
LOW_HEIGHT = 360

# The text in the search box of the last page, how much of its end is selected, and the page with its scroll position.
SEARCHED = "pal"
SELECTED = 2
LAST_BOX = f"{BOX_OF}({tab_at(TABS - 1)})"
LAST_DOWN = f"{PAGE_OF}({tab_at(TABS - 1)}).scrollTop"

# The scroll position of the first page, and the text, the selection and the scroll position of the last one.
KEPT = f"[{PAGE_DOWN}, {LAST_BOX}.value, {LAST_BOX}.selectionStart, {LAST_BOX}.selectionEnd, {LAST_DOWN}]"
ALL_KEPT = [SCROLLED, SEARCHED, len(SEARCHED) - SELECTED, len(SEARCHED), SCROLLED]


# Docks the first tab with its contents, and types, selects and scrolls in the last page.
def fill_pages(contents, page):
    page.click_element(tab_at(0))
    page.wait_for(is_focused(f"{BOX_OF}({tab_at(0)})"), True)
    fill_page(contents, page)
    pick(page, 0, DOCK_LEFT)
    use_last_tab(page)
    page.click_element(LAST_BOX)
    page.type_text(SEARCHED)

    for _ in range(SELECTED):
        page.press_key("ArrowLeft", SHIFT)

    page.value(f"{PAGE_DOWN} = {SCROLLED}")
    page.value(f"{LAST_DOWN} = {SCROLLED}")
    page.wait_for(KEPT, ALL_KEPT)


# Checks under the name that both pages are as the user left them, while the border has the focus.
def check_kept(contents, page, results, name):
    state = contents.read(CONTENTS)
    expected = replace(USED, focused=NEW_TAB)
    results.check(f"Contents {name}", state == expected, f"the contents are {state}, expected {expected}")
    results.check_value(page, f"Texts and scroll positions {name}", f"[{KEPT}, {is_focused(BORDER)}]", [ALL_KEPT, True])


# Moves the border by the mouse and by a key, and checks both pages after each step.
def check_steps(contents, page, results):
    sides = page.value(SIDES)
    end = drag_drawn_border(page, DISTANCE)
    check_sides(page, results, "Pages with contents during a drag", moved(sides, DISTANCE))
    check_kept(contents, page, results, "during a drag of a border between pages")
    page.release(end)
    check_kept(contents, page, results, "after a drag of a border between pages")
    drag_drawn_border(page, -DISTANCE)
    page.press_key("Escape")
    check_kept(contents, page, results, "after Escape in a drag of a border between pages")
    page.release(end)
    page.press_key("ArrowRight")
    check_sides(page, results, "Pages with contents after a key", moved(sides, DISTANCE + KEY_STEP))
    check_kept(contents, page, results, "after a key moved a border between pages")


# Runs every check of this file on the page once the app runs.
def check_page_border_contents(contents, page, results):
    try:
        prepare(page)
        page.set_size(PAGE_WIDTH, LOW_HEIGHT)
        fill_pages(contents, page)
        check_steps(contents, page, results)
    finally:
        page.save_screenshot("Page-border-contents")
        leave_app(page)
