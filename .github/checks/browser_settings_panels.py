# The checks of the panel with the categories on the Settings page and on the Randomizer Settings page in a real
# browser, for browser_subpath.py. On each page the mouse moves, resizes, hides and opens the panel. The user then opens
# another category and goes back and forward, which leaves the panel as it is. A further tab with the same page begins
# with the arrangement that the user gave this page last, and each of the two tabs then has its own.
from browser_app import PLUS, check_near, page_button, wait_for_start
from browser_border_parts import BORDER, DISTANCE, IS_OPEN, PAGE_SIZE, WIDTHS, check_widths, drag_drawn_border
from browser_category_parts import RANDOMIZER_CATEGORIES, SETTINGS_CATEGORIES, category_button, check_category
from browser_docked_parts import use_tab
from browser_edge import Edge
from browser_history import BACK, FORWARD, button_of
from browser_page import NEXT_DRAWN
from browser_panel_parts import MAIN, hide_button, open_by_strip
from browser_panel_places import AREA, NEAR_EDGE, drop_panel, part, shares_of, stands_at
from cases.border_cases import PANEL
from cases.geometry import right
from cases.new_tab_page import PAGES, SETTINGS_PAGE
from driver.point import Point

# The title of the page with the settings of the randomizer.
RANDOMIZER_PAGE = PAGES[0]

# The header by which the mouse drags the panel.
HANDLE = f"{AREA}.querySelector('.panel-handle')"

# Whether the panel is open, as 100 or 0, and then the left, the top, the width and the height of the panel or its strip
# and of the main part in percent of their page. The buttons of the history make a page lower and change no share.
STATE = f"[{IS_OPEN} ? 100 : 0, ...{shares_of(PANEL, MAIN)}]"


# Checks under the name that the panel stands along the whole side of its page.
def check_side(page, results, name, side):
    panel, whole = page.area_of(part(PANEL)), page.area_of(AREA)
    results.check(name, page.value(IS_OPEN) and stands_at(panel, whole, side, None) and panel.width < whole.width / 2,
        f"the panel is at {panel} in the page at {whole}, expected {side}")


# Checks under the name that the panel and the main part are in the state.
def check_state(page, results, name, state):
    check_near(page, results, name, STATE, state)


# Drags the panel by its header to the left or the right edge of its page.
def drag_to_edge(page, side):
    whole = page.area_of(AREA)
    left = {Edge.LEFT: whole.left + NEAR_EDGE, Edge.RIGHT: right(whole) - NEAR_EDGE}[side]
    page.value(NEXT_DRAWN)
    drop_panel(page, HANDLE, Point(left, whole.center.top))


# Drags the border beside the panel by the distance, and checks under the name that the panel gets wider by as much as
# the main part gets narrower.
def widen_panel(page, results, name, distance):
    panel, main = page.value(WIDTHS)
    page.release(drag_drawn_border(page, BORDER, distance))
    check_widths(page, results, name, panel + abs(distance), main - abs(distance))


# Hides the panel, and returns the state then.
def hide_panel(page):
    page.click_element(hide_button(PANEL))
    page.wait_for(IS_OPEN, False)
    return page.value(STATE)


# Checks on the page with the title that the panel stands at the left at first, that a drag moves it to the right edge
# and one of its border makes it wider, and that it hides to a strip that opens it as it was.
def check_panel(page, results, title):
    check_side(page, results, f"Categories of {title} at first", Edge.LEFT)
    drag_to_edge(page, Edge.RIGHT)
    check_side(page, results, f"Categories of {title} after a drag to the right edge", Edge.RIGHT)
    widen_panel(page, results, f"Border beside the categories of {title}", -DISTANCE)
    state = page.value(STATE)
    _, _, _, panel_width, _, _, _, main_width, _ = state
    is_open, _, _, strip_width, _, _, _, wide_main_width, _ = hide_panel(page)
    results.check(f"Categories of {title} hidden",
        is_open == 0 and strip_width < panel_width / 2 and wide_main_width > main_width,
        f"the strip takes {strip_width} and the main part {wide_main_width} percent of the width, before {state}")
    open_by_strip(page, PANEL)
    check_state(page, results, f"Categories of {title} opened again", state)


# Goes back to the first of the two categories and forward to the other one. Checks that each of them shows and that the
# panel, which is as the word tells, and the main part keep the state.
def check_back_and_forward(page, results, categories, word, state):
    for button, category in zip((BACK, FORWARD), categories, strict=True):
        page.click_element(button_of(button))
        check_category(page, results, f"{button} to {category} beside a panel that is {word}", category)
        check_state(page, results, f"Panel that is {word} after {button} to {category}", state)


# Opens the other one of the two categories while the first one shows, and goes back and forward, first with the open
# panel and then with the hidden one. Then drags the panel and its border beside the other category. The panel stands at
# the right again in the end.
def check_other_category(page, results, first, other):
    state = page.value(STATE)
    page.click_element(category_button(other))
    check_category(page, results, f"{other} opened beside a moved panel", other)
    check_state(page, results, f"Panel after {other} opened", state)
    check_back_and_forward(page, results, (first, other), "open", state)
    check_back_and_forward(page, results, (first, other), "hidden", hide_panel(page))
    open_by_strip(page, PANEL)

    for side in (Edge.LEFT, Edge.RIGHT):
        drag_to_edge(page, side)
        check_side(page, results, f"{side} edge after a drag of the panel beside {other}", side)

    widen_panel(page, results, f"Border of the panel beside {other}", -DISTANCE)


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
    open_by_strip(page, PANEL)
    check_state(page, results, f"{title} in a further tab once the panel is open", opened)
    drag_to_edge(page, Edge.LEFT)
    check_side(page, results, f"Categories of {title} moved in the further tab", Edge.LEFT)
    widen_panel(page, results, f"Border beside the categories of {title} in the further tab", DISTANCE)
    changed = page.value(STATE)
    use_tab(page, place)
    check_state(page, results, f"{title} in the first tab after a change in the further one", hidden)
    open_by_strip(page, PANEL)
    drag_to_edge(page, Edge.LEFT)
    use_tab(page, place + 1)
    check_state(page, results, f"{title} in the further tab after a change in the first one", changed)


# Runs every check of this file on the page once the app runs.
def check_settings_panels(page, results):
    wait_for_start(page)
    page.set_size(*PAGE_SIZE)
    page.click_element(page_button(SETTINGS_PAGE))
    check_panel(page, results, SETTINGS_PAGE)
    check_other_category(page, results, *SETTINGS_CATEGORIES)
    page.save_screenshot("Categories-at-the-right")
    check_further_tab(page, results, SETTINGS_PAGE, 0)
    page.click_element(PLUS)
    page.click_element(page_button(RANDOMIZER_PAGE))
    check_panel(page, results, RANDOMIZER_PAGE)
    check_other_category(page, results, RANDOMIZER_CATEGORIES[0], RANDOMIZER_CATEGORIES[-1])
    page.save_screenshot("Categories-of-the-randomizer")
    check_further_tab(page, results, RANDOMIZER_PAGE, 2)
