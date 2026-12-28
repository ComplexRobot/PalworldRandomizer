# The checks that the panels of a page stay as the user left them on each of its subpages, in a real browser, for
# browser_subpath.py. These pages have no subpages yet, so the checks give each one a history whose entries stand for
# them. browser_settings_panels.py checks the same on the two pages with categories, which are their subpages.
from browser_app import PLUS, SET_HISTORY, check_near, page_button, wait_for_start
from browser_border_parts import BORDER, PAGE_SIZE, PLACES, move_border
from browser_history import BACK, FORWARD, button_of, check_open, right_click
from browser_panel_parts import ABOVE, PAGE, RIGHT, hide_button, strip_of
from cases.new_tab_page import FOUND_PAGE, FOUND_PANEL

# The titles of the pages, each with those of its panels.
PANELS = {PAGE: (ABOVE, RIGHT), FOUND_PAGE: (FOUND_PANEL,)}


# Moves a border on a subpage of the page with the title, goes back to the one before and checks that the open panels
# stay. Hides them there, goes forward and checks that they stay hidden.
def check_subpages(page, results, title, panels):
    page.value(SET_HISTORY)
    page.area_of(button_of(BACK))
    move_border(page, BORDER)
    places = page.value(PLACES)
    page.click_element(button_of(BACK))
    right_click(page, BACK)
    check_open(page, results, f"Subpage of {title} after a click on back", BACK, ["Second", title])
    page.press_key("Escape")
    check_near(page, results, f"Open panels of {title} on the subpage before", PLACES, places)

    for panel in panels:
        page.click_element(hide_button(panel))
        page.area_of(strip_of(panel))

    places = page.value(PLACES)
    page.click_element(button_of(FORWARD))
    right_click(page, FORWARD)
    check_open(page, results, f"Subpage of {title} after a click on forward", FORWARD, ["Fifth", "Sixth"])
    page.press_key("Escape")
    check_near(page, results, f"Hidden panels of {title} on the subpage after", PLACES, places)
    page.save_screenshot(f"Subpage-of-{title}")


# Runs every check of this file on the page once the app runs, on each page in a tab of its own.
def check_all_subpages(page, results):
    wait_for_start(page)
    page.set_size(*PAGE_SIZE)

    for title, panels in PANELS.items():
        page.click_element(PLUS)
        page.click_element(page_button(title))
        check_subpages(page, results, title, panels)
