# The checks that the menu of a panel at the bottom of the window shows all its rows at once, for browser_subpath.py. It
# opens above its button, or over it in a web view without position-area, because the room below the button is too low.
# It also does when it was open below its button right before.
from browser_app import IS_INSIDE, LEAVE_OUT_POSITION_AREA, MENU, TOLERANCE, close_menu, page_button, start_with_focus
from browser_page import NEXT_DRAWN
from browser_panel_parts import PAGE
from browser_panel_places import BOTTOM_EDGE, FIRST_ROW, MOVE_BUTTON, go_to_row, move_by_menu
from desktop.least_window import START_SIZE

# Whether the open menu lies in the window with all its rows in view, and whether it ends above its button.
MENU_PLACE = f"""((menu, button) => [{IS_INSIDE}(menu) && menu.scrollHeight <= menu.clientHeight,
    menu.getBoundingClientRect().bottom <= button.getBoundingClientRect().top + {TOLERANCE}])({MENU}, {MOVE_BUTTON})"""

# Picks the row with the focus once the browser has drawn the open menu, and opens the menu again before the browser
# draws the page, as a key can that comes before the next frame.
PICK_AND_REOPEN = f"""(async () => {{
    await {NEXT_DRAWN};
    document.activeElement.click();
    await null;
    {MOVE_BUTTON}.click();
}})()"""


# Checks the place of the open menu of the panel at the bottom under the name, and closes the menu.
def check_menu(page, results, name, place):
    results.check_value(page, name, MENU_PLACE, place)
    page.save_screenshot(name)
    close_menu(page)


# Runs every check of this file on the page once the app runs.
def check_panel_menu_place(page, results):
    start_with_focus(page)
    page.set_size(*START_SIZE)
    page.click_element(page_button(PAGE))
    move_by_menu(page, results, BOTTOM_EDGE)
    go_to_row(page, BOTTOM_EDGE)
    check_menu(page, results, "Menu of a panel at the bottom", [True, True])
    move_by_menu(page, results, FIRST_ROW)
    page.value(NEXT_DRAWN)
    go_to_row(page, BOTTOM_EDGE)
    page.value(PICK_AND_REOPEN)
    check_menu(page, results, "Menu of a panel at the bottom opened again at once", [True, True])
    page.value(LEAVE_OUT_POSITION_AREA)
    go_to_row(page, BOTTOM_EDGE)
    check_menu(page, results, "Menu of a panel at the bottom without position-area", [True, False])
