# The checks that the menu of a panel at the bottom of the window shows all its rows at once, for browser_subpath.py. It
# opens above its button, or over it in a web view without position-area, because the room below the button is too low.
from browser_app import LEAVE_OUT_POSITION_AREA, MENU, TOLERANCE, page_button, wait_for_start
from browser_docked_tabs import FIRST_SIZE
from browser_panel_moves import MOVE_BUTTON, go_to_row, move_by_menu
from browser_panel_parts import PAGE

# The row of the place at the bottom of the page.
BOTTOM_ROW = "Bottom edge"

# Whether the open menu lies in the window with all its rows in view, and whether it ends above its button.
MENU_PLACE = f"""((menu, button) => {{
    const {{ left, top, right, bottom }} = menu.getBoundingClientRect();
    return [left >= 0 && top >= 0 && right <= innerWidth && bottom <= innerHeight
        && menu.scrollHeight <= menu.clientHeight, bottom <= button.getBoundingClientRect().top + {TOLERANCE}];
}})({MENU}, {MOVE_BUTTON})"""


# Opens the menu of the panel at the bottom, checks its place under the name and closes it.
def check_menu(page, results, name, place):
    go_to_row(page, BOTTOM_ROW)
    results.check_value(page, name, MENU_PLACE, place)
    page.save_screenshot(name.replace(" ", "-"))
    page.press_key("Escape")
    page.wait_for(f"{MENU} === null", True)


# Runs every check of this file on the page once the app runs.
def check_panel_menu_place(page, results):
    wait_for_start(page)
    page.emulate_focus()
    page.set_size(*FIRST_SIZE)
    page.click_element(page_button(PAGE))
    move_by_menu(page, results, BOTTOM_ROW)
    check_menu(page, results, "Menu of a panel at the bottom", [True, True])
    page.value(LEAVE_OUT_POSITION_AREA)
    check_menu(page, results, "Menu of a panel at the bottom without position-area", [True, False])
