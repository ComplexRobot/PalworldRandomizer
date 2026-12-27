# The checks of the panel with the categories on the Settings page and on the Randomizer Settings page in a real
# browser, for browser_subpath.py. On each page the mouse moves, resizes, hides and opens the panel. On the Settings
# page the user then opens another category and goes back and forward, which leaves the panel as it is. A further tab
# with the same page begins with the arrangement that the user gave this page last, and each of the two tabs then has
# its own.
import json

from browser_app import PLUS, page_button, wait_for_start
from browser_borders import BORDER, DISTANCE, IS_OPEN, PAGE_SIZE, WIDTHS, all_near, check_widths, drag_border
from browser_categories import check_category
from browser_category_parts import LICENSES_CATEGORY, PANEL, SETUP, category_button
from browser_docked_tabs import NEXT_DRAWN
from browser_history import BACK, FORWARD, button_of
from browser_menu import tab_at
from browser_panel_moves import AREA, DROP_AREA, NEAR_EDGE, part, stands_at
from browser_panel_parts import MAIN, hide_button, strip_of
from cases.geometry import right
from cases.new_tab_page import PAGES, SETTINGS_PAGE
from driver.point import Point

# The title of the page with the settings of the randomizer.
RANDOMIZER_PAGE = PAGES[0]

# The header by which the mouse drags the panel.
HANDLE = f"{AREA}.querySelector('.panel-handle')"

# Whether the panel is open, as 100 or 0, and then the left, the top, the width and the height of the panel or its strip
# and of the main part in percent of their page. The buttons of the history make a page lower and change no share.
STATE = f"""(area => [{IS_OPEN} ? 100 : 0, ...{json.dumps([PANEL, MAIN])}
    .map(name => [...{AREA}.children].find(part => part.dataset.part === name).getBoundingClientRect())
    .flatMap(part => [(part.left - area.left) / area.width, (part.top - area.top) / area.height,
        part.width / area.width, part.height / area.height]).map(share => 100 * share)])
    ({AREA}.getBoundingClientRect())"""


# Checks under the name that the panel stands along the whole side of its page.
def check_side(page, results, name, side):
    panel, whole = page.area_of(part(PANEL)), page.area_of(AREA)
    results.check(name, page.value(IS_OPEN) and stands_at(panel, whole, side, None) and panel.width < whole.width / 2,
        f"the panel is at {panel} in the page at {whole}, expected {side}")


# Checks under the name that the panel and the main part are in the state.
def check_state(page, results, name, state):
    reached = page.waits_for(all_near(STATE, state), True)
    results.check(name, reached, f"the panel and the main part are at {page.value(STATE)}, expected {state}")


# Drags the panel by its header to the left or the right edge of its page.
def drag_to_edge(page, side):
    whole = page.area_of(AREA)
    end = Point(whole.left + NEAR_EDGE if side == "Left" else right(whole) - NEAR_EDGE, whole.center.top)
    page.value(NEXT_DRAWN)
    page.press(page.area_of(HANDLE).center)
    page.drag(end)
    page.area_of(DROP_AREA)
    page.release(end)
    page.wait_for(f"{DROP_AREA} === null", True)


# Drags the border beside the panel by the distance, and checks under the name that the panel gets wider by as much as
# the main part gets narrower.
def widen_panel(page, results, name, distance):
    panel, main = page.value(WIDTHS)
    page.value(NEXT_DRAWN)
    page.release(drag_border(page, BORDER, distance))
    check_widths(page, results, name, panel + DISTANCE, main - DISTANCE)


# Hides the panel, and returns the state then.
def hide_panel(page):
    page.click_element(hide_button(PANEL))
    page.wait_for(IS_OPEN, False)
    return page.value(STATE)


# Opens the panel by its strip.
def open_panel(page):
    page.click_element(strip_of(PANEL))
    page.wait_for(IS_OPEN, True)


# Checks on the page with the title that the panel stands at the left at first, that a drag moves it to the right edge
# and one of its border makes it wider, and that it hides to a strip that opens it as it was.
def check_panel(page, results, title):
    check_side(page, results, f"Categories of {title} at first", "Left")
    drag_to_edge(page, "Right")
    check_side(page, results, f"Categories of {title} after a drag to the right edge", "Right")
    widen_panel(page, results, f"Border beside the categories of {title}", -DISTANCE)
    state = page.value(STATE)
    is_open, _, _, width, _, _, _, main_width, _ = hide_panel(page)
    results.check(f"Categories of {title} hidden", is_open == 0 and width < state[3] / 2 and main_width > state[7],
        f"the strip takes {width} and the main part {main_width} percent of the width, before {state}")
    open_panel(page)
    check_state(page, results, f"Categories of {title} opened again", state)


# Goes back to Setup and forward to the licenses. Checks that each category shows and that the panel, which is as the
# word tells, and the main part keep the state.
def check_back_and_forward(page, results, word, state):
    for button, category in ((BACK, SETUP), (FORWARD, LICENSES_CATEGORY)):
        page.click_element(button_of(button))
        check_category(page, results, f"{button} beside a panel that is {word}", category)
        check_state(page, results, f"Panel that is {word} after {button}", state)


# Opens the licenses and goes back and forward, first with the open panel and then with the hidden one. Then drags the
# panel and its border on the licenses. The panel stands at the right again in the end.
def check_other_categories(page, results):
    state = page.value(STATE)
    page.click_element(category_button(LICENSES_CATEGORY))
    check_category(page, results, "Category opened beside a moved panel", LICENSES_CATEGORY)
    check_state(page, results, "Panel after another category opened", state)
    check_back_and_forward(page, results, "open", state)
    check_back_and_forward(page, results, "hidden", hide_panel(page))
    open_panel(page)

    for side in ("Left", "Right"):
        drag_to_edge(page, side)
        check_side(page, results, f"{side} edge after a drag of the panel beside {LICENSES_CATEGORY}", side)

    widen_panel(page, results, f"Border of the panel beside {LICENSES_CATEGORY}", -DISTANCE)


# Brings the tab at the place into use.
def use_tab(page, place):
    page.click_element(tab_at(place))
    page.wait_for(f"{tab_at(place)}.ariaSelected", "true")


# Hides the panel in the tab at the place, opens the page with the title in a further tab, and checks that this one
# begins with the same places, sizes and hidden panel. Then changes the panel in each of the two tabs, and checks that
# the other tab stays as it is.
def check_further_tab(page, results, title, place):
    opened = page.value(STATE)
    hidden = hide_panel(page)
    page.click_element(PLUS)
    page.click_element(page_button(title))
    page.area_of(AREA)
    check_state(page, results, f"{title} in a further tab with the panel hidden", hidden)
    open_panel(page)
    check_state(page, results, f"{title} in a further tab once the panel is open", opened)
    drag_to_edge(page, "Left")
    check_side(page, results, f"Categories of {title} moved in the further tab", "Left")
    widen_panel(page, results, f"Border beside the categories of {title} in the further tab", DISTANCE)
    changed = page.value(STATE)
    use_tab(page, place)
    check_state(page, results, f"{title} in the first tab after a change in the further one", hidden)
    open_panel(page)
    drag_to_edge(page, "Left")
    use_tab(page, place + 1)
    check_state(page, results, f"{title} in the further tab after a change in the first one", changed)


# Runs every check of this file on the page once the app runs.
def check_settings_panels(page, results):
    wait_for_start(page)
    page.set_size(*PAGE_SIZE)
    page.click_element(page_button(SETTINGS_PAGE))
    check_panel(page, results, SETTINGS_PAGE)
    check_other_categories(page, results)
    page.save_screenshot("Categories-at-the-right")
    check_further_tab(page, results, SETTINGS_PAGE, 0)
    page.click_element(PLUS)
    page.click_element(page_button(RANDOMIZER_PAGE))
    check_panel(page, results, RANDOMIZER_PAGE)
    page.save_screenshot("Categories-of-the-randomizer")
    check_further_tab(page, results, RANDOMIZER_PAGE, 2)
