import math
from collections.abc import Callable

from cases.border_cases import PANEL
from cases.case import Case
from cases.case_context import FIRST_TAB, CaseContext
from cases.geometry import point_in, right
from cases.language_cases import LANGUAGE_LABEL
from cases.new_tab_page import SETTINGS_PAGE
from cases.scrolling import WHEEL_DISTANCE
from cases.settings_page import CLICK_SETTINGS_BUTTON, open_settings_page
from cases.shortcut_action import ShortcutAction
from cases.shortcuts import shortcut_for
from cases.tab_menu import pick_in_tab_menu
from cases.window_edge import DOCK_ROWS, WindowEdge
from driver.key import Key
from driver.point import Point
from driver.role import Role

# The two categories of the Settings page.
SETUP = "Setup"
LICENSES = "Licenses"

# The place of the tab with the Settings page, which opens beside the first one, counting from 0.
SETTINGS_TAB = 1

# Where the case clicks into the docked page, as fractions of its width and height: right of the categories and below
# the closed section of the licenses, where the page is empty.
EMPTY_PLACE = (0.8, 0.8)

# The names of the buttons of the app that go through what the user opened in a tab.
BACK = "Back"
FORWARD = "Forward"

# How far the place of a category may be from its former one on the screen, because the systems round it.
PLACE_TOLERANCE = 1

# The names of the cases of the categories, of their places, of a docked page with a history and of the keys on the
# buttons.
CATEGORIES_CASE_NAME = "The back and forward buttons go through the opened categories"
REOPENED_CASE_NAME = "A category that opens again is where the user left it"
DOCKED_HISTORY_CASE_NAME = "The shortcut for back acts on the docked page in use"
HISTORY_KEYS_CASE_NAME = "The back and forward buttons keep the keys at both ends"


# Goes back from Licenses to Setup, which the user opened before, and forward to Licenses again. Calls after_click with
# the name of the button between each click and the look at the page.
def go_back_and_forward(context: CaseContext, after_click: Callable[[str], None] = lambda name: None) -> None:
    for name, category in ((BACK, SETUP), (FORWARD, LICENSES)):
        _click(context, name)
        after_click(name)
        _wait_for_category(context, f"click {name!r}", category)


# The Settings page opens with Setup, which a key scrolls at once. Once the user opened Licenses in the list of the
# categories, the buttons of the app go back and forward between the two.
def buttons_go_through_the_categories(context: CaseContext) -> None:
    _open_licenses(context, lambda: _scroll_by_a_key(context))
    go_back_and_forward(context)


# Opens the Settings page, which shows Setup, and then Licenses in it. Calls in_setup between the two.
def _open_licenses(context: CaseContext, in_setup: Callable[[], None] = lambda: None) -> None:
    open_settings_page(context)
    _wait_for_category(context, CLICK_SETTINGS_BUTTON, SETUP)
    in_setup()
    _click(context, LICENSES)
    _wait_for_category(context, f"click {LICENSES!r}", LICENSES)


# How far down the first dropdown of Setup is on the screen.
def _setup_top(context: CaseContext) -> float:
    return context.locators().dropdown(LANGUAGE_LABEL).bounds.top


# Presses Down, which moves the first dropdown of Setup up, although the user has clicked nothing on the page.
def _scroll_by_a_key(context: CaseContext) -> None:
    before = _setup_top(context)
    context.actions.press_keys(Key.DOWN)
    context.wait("press Down on the opened page", f"the dropdown {LANGUAGE_LABEL!r} further up than before",
        lambda: _setup_top(context), lambda now: now < before)


# Turns the wheel over Setup, and returns how far down its first dropdown then is.
def _scroll_by_the_wheel(context: CaseContext) -> float:
    dropdown = context.locators().dropdown(LANGUAGE_LABEL).bounds
    page = context.locators().page_area(SETTINGS_PAGE)
    context.actions.turn_wheel(Point(dropdown.left - WHEEL_DISTANCE, page.center.top), 1)
    return context.wait_at_rest("turn the wheel over Setup",
        f"the dropdown {LANGUAGE_LABEL!r} further up than before", lambda: _setup_top(context),
        lambda now: now < dropdown.top)


# The user scrolls Setup and opens Licenses. Setup is at the same place again after a click on it in the list, and once
# the user went back over both.
def category_opens_where_the_user_left_it(context: CaseContext) -> None:
    _open_licenses(context)
    _click(context, SETUP)
    _wait_for_category(context, f"click {SETUP!r}", SETUP)
    place = _scroll_by_the_wheel(context)

    for to_licenses, to_setup in ((LICENSES, SETUP), (BACK, BACK)):
        _click(context, to_licenses)
        _wait_for_category(context, f"click {to_licenses!r}", LICENSES)
        _click(context, to_setup)
        _wait_for_category(context, f"click {to_setup!r}", SETUP)
        context.settle(f"click {to_setup!r}", f"the category {SETUP!r} at its place {place}",
            lambda: _setup_top(context), lambda now: abs(now - place) <= PLACE_TOLERANCE)


# Clicks the button of the name once it shows.
def _click(context: CaseContext, name: str) -> None:
    context.click_button(f"look for {name!r}", name)


# Requires that the step left the page with the category alone, and that it stays. The page moves down once the user
# opened a second category, because the buttons of back and forward then show above it. A click before that could miss.
def _wait_for_category(context: CaseContext, step: str, category: str) -> None:
    context.settle(step, f"the category {category!r} alone", lambda: _shown_categories(context),
        lambda shown: shown == [category])


# The categories whose contents the page shows: Setup by the dropdown of the language, and Licenses by the section of
# that name, which lies at the right of the button of that name in the list. A small page hides the list to a strip with
# the title of the panel, and then nothing else has that name.
def _shown_categories(context: CaseContext) -> list[str]:
    locators = context.locators()
    licenses = locators.named(LICENSES)
    is_list_hidden = bool(locators.buttons(PANEL))
    list_end = -math.inf if is_list_hidden else min(
        (right(button.bounds) for button in locators.buttons(LICENSES)), default=math.inf)
    is_shown = {
        SETUP: any(control.role is Role.COMBO_BOX for control in locators.named(LANGUAGE_LABEL)),
        LICENSES: any(control.bounds.left >= list_end for control in licenses),
    }
    return [category for category, shown in is_shown.items() if shown]


# The user docks the Settings page with its second category at the bottom edge, where it is as wide as before. The
# shortcut for back leaves it alone while the page above it is in use. After a click into the docked page, the shortcut
# goes back there. Every target hands this shortcut to the app.
def back_shortcut_acts_on_the_docked_page_in_use(context: CaseContext) -> None:
    back = shortcut_for(context.profile.operating_system, ShortcutAction.BACK)
    dock_bottom = DOCK_ROWS[WindowEdge.BOTTOM]
    _open_licenses(context)
    pick_in_tab_menu(context, SETTINGS_TAB, dock_bottom)
    context.click_tab(FIRST_TAB)
    _wait_for_category(context, f"click {dock_bottom!r} and then tab 1", LICENSES)
    context.actions.press_keys(*back.chord)
    _wait_for_category(context, f"press {back.text} in the page above the docked one", LICENSES)
    context.actions.click(point_in(context.locators().page_area(SETTINGS_PAGE), *EMPTY_PLACE))
    context.settle("click into the docked page", "its tab selected", lambda: context.strip().selected_index,
        lambda index: index == SETTINGS_TAB)
    context.actions.press_keys(*back.chord)
    _wait_for_category(context, f"press {back.text} in the docked page", SETUP)


# The buttons lead to the first and to the last category that the user opened. The clicked button has the keys there,
# and the shortcut for back works at once.
def buttons_keep_the_keys_at_both_ends(context: CaseContext) -> None:
    back = shortcut_for(context.profile.operating_system, ShortcutAction.BACK)
    _open_licenses(context)
    _click_with_the_keys(context, BACK, SETUP)
    _click_with_the_keys(context, FORWARD, LICENSES)
    context.actions.press_keys(*back.chord)
    _wait_for_category(context, f"press {back.text} after a click on {FORWARD!r}", SETUP)


# Clicks the button, and requires that the category shows and the button has the keys.
def _click_with_the_keys(context: CaseContext, button: str, category: str) -> None:
    _click(context, button)
    _wait_for_category(context, f"click {button!r}", category)
    clicked_button_keeps_the_keys(context, button)


# Requires that the click on the button of the name gave it alone the keys, and that it keeps them, also once the page
# changed.
def clicked_button_keeps_the_keys(context: CaseContext, name: str) -> None:
    context.settle(f"click {name!r}", f"the button {name!r} with the keys",
        lambda: [control.name for control in context.locators().focused()], lambda names: names == [name])


# The cases of the categories, the same on every target.
CATEGORY_CASES = (
    Case(CATEGORIES_CASE_NAME, buttons_go_through_the_categories),
    Case(REOPENED_CASE_NAME, category_opens_where_the_user_left_it),
    Case(DOCKED_HISTORY_CASE_NAME, back_shortcut_acts_on_the_docked_page_in_use),
    Case(HISTORY_KEYS_CASE_NAME, buttons_keep_the_keys_at_both_ends),
)
