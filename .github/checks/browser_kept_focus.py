# The checks that the page in use has the keyboard, for browser_subpath.py, on a page with three tabs. A page comes into
# use whose last control lies in a panel that the narrow page hides. The focus then leaves a border and the tab strip.
# Each time a letter has to reach the page in use.
from browser_app import IS_VISIBLE, close_menu, is_focused, page_button
from browser_category_parts import SETUP, category_button
from browser_docked_parts import CLOSE_TAB, DOCK_LEFT, PAGE_OF, TABS, open_by_mouse, pick, prepare, use_last_tab
from browser_edge import Edge
from browser_menu import tab_at
from browser_mouse import Mouse
from browser_page import NEXT_DRAWN
from browser_page_borders import BORDER, BORDER_COUNT
from browser_tab_drops import drop_first_tab
from cases.new_tab_page import SETTINGS_PAGE
from cases.window_edge import UNDOCK
from desktop.least_window import START_SIZE
from driver.point import Point

# The key that the checks type, and the script that notes where each key arrives.
LETTER = "KeyT"
NOTE_KEYS = "document.addEventListener('keydown', event => { globalThis.keyTarget = event.target; }, true)"

# The place in the strip of the tab in use, and that of the tab whose page got the last key, or -1 for none.
KEY_PLACES = f"""[tab => tab.ariaSelected === 'true', tab => {PAGE_OF}(tab).contains(globalThis.keyTarget ?? null)]
    .map(accept => [...document.querySelectorAll('.tab')].findIndex(accept))"""

# A width that has no room for two pages, in CSS pixels.
SMALL_WIDTH = 600

# How far the mouse drags a tab along the strip, in CSS pixels.
DISTANCE = 10


# Types a letter, and checks under the name that the tab at the place is in use and that its page gets the letter.
def check_letter(page, results, name, place):
    page.value(NEXT_DRAWN)
    page.value("globalThis.keyTarget = null")
    page.press_key(LETTER)
    results.check_value(page, name, KEY_PLACES, [place, place])


# Gives the focus to a control in the panel of the first page, which is in use alone, brings the last tab into use and
# docks the first one. Its page is then too narrow for the panel.
def leave_in_a_panel(page):
    page.click_element(category_button(SETUP))
    use_last_tab(page)
    pick(page, 0, DOCK_LEFT)
    page.wait_for(f"{IS_VISIBLE}({category_button(SETUP)})", False)


# Brings the page with the hidden control into use by the menu, by a click on its tab and by a drag of the tab.
def check_hidden_control(page, results):
    page.set_size(*START_SIZE)
    page.click_element(tab_at(0))
    page.click_element(page_button(SETTINGS_PAGE))
    leave_in_a_panel(page)
    pick(page, 0, UNDOCK)
    check_letter(page, results, "Letter after a tab came back to the middle by its menu", 0)
    leave_in_a_panel(page)
    page.click_element(tab_at(0))
    check_letter(page, results, "Letter after a click on a docked tab", 0)
    pick(page, 0, UNDOCK)
    leave_in_a_panel(page)
    drop_first_tab(page, Mouse(page), Edge.RIGHT)
    check_letter(page, results, "Letter after the drag of a docked tab", 0)


# Gives the focus to the only border between the pages.
def focus_border(page):
    page.wait_for(BORDER_COUNT, 1)
    page.value(f"{BORDER}.focus()")
    page.wait_for(is_focused(BORDER), True)


# Takes the border with the focus away by a small window and by the end of the docked tab, which leaves two tabs.
def check_lost_border(page, results):
    use_last_tab(page)
    focus_border(page)
    page.set_size(SMALL_WIDTH, START_SIZE[1])
    page.wait_for(BORDER_COUNT, 0)
    check_letter(page, results, "Letter after a small window took a border away", TABS - 1)
    page.set_size(*START_SIZE)
    focus_border(page)
    pick(page, 0, CLOSE_TAB)
    page.wait_for(BORDER_COUNT, 0)
    check_letter(page, results, "Letter after the end of a tab took a border away", TABS - 2)


# Gives the focus to the selected tab as the keyboard does, and then clicks, drags and right-clicks the tab.
def check_focused_tab(page, results):
    place = TABS - 2
    tab = tab_at(place)

    # Presses the tab and drags it a little along the strip.
    def drag():
        start = page.area_of(tab).center
        page.drag_by_mouse(start, Point(start.left + DISTANCE, start.top))

    # Opens the menu of the tab and closes it.
    def open_menu():
        open_by_mouse(page, place)
        close_menu(page)

    for name, act in (("a click on", lambda: page.click_element(tab)), ("a drag of", drag), ("the menu of", open_menu)):
        page.value(f"{tab}.focus({{ focusVisible: true }})")
        page.wait_for(is_focused(tab), True)
        act()
        check_letter(page, results, f"Letter after {name} the selected tab with the focus", place)


# Runs every check of this file on the page once the app runs.
def check_kept_focus(page, results):
    prepare(page)
    page.value(NOTE_KEYS)
    check_hidden_control(page, results)
    check_lost_border(page, results)
    check_focused_tab(page, results)
    page.save_screenshot("Kept-focus")
