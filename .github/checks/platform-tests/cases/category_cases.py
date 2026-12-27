import math
from collections.abc import Callable

from cases.border_cases import PANEL
from cases.case import Case
from cases.case_context import FIRST_TAB, CaseContext
from cases.docking_cases import pick_in_tab_menu
from cases.geometry import point_in, right
from cases.language_cases import LANGUAGE_LABEL
from cases.new_tab_page import SETTINGS_PAGE
from cases.panel_page import buttons_named
from cases.settings_page import open_settings_page
from cases.shortcut_action import ShortcutAction
from cases.shortcuts import shortcut_for
from cases.window_edge import DOCK_ROWS, WindowEdge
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


# Goes back from Licenses to Setup, which the user opened before, and forward to Licenses again. Calls after_click
# between each click and the look at the page.
def go_back_and_forward(context: CaseContext, after_click: Callable[[], None] = lambda: None) -> None:
    for name, category in ((BACK, SETUP), (FORWARD, LICENSES)):
        _click(context, name)
        after_click()
        _wait_for_category(context, f"click {name!r}", category)


# The Settings page opens with Setup. Once the user opened Licenses in the list of the categories, the buttons of the
# app go back and forward between the two.
def buttons_go_through_the_categories(context: CaseContext) -> None:
    open_settings_page(context)
    _wait_for_category(context, "click the settings button", SETUP)
    _click(context, LICENSES)
    _wait_for_category(context, f"click {LICENSES!r}", LICENSES)
    go_back_and_forward(context)


# Clicks the button of the name once it shows.
def _click(context: CaseContext, name: str) -> None:
    button, = context.wait(f"look for {name!r}", f"one button {name!r}", lambda: buttons_named(context, name),
        lambda buttons: len(buttons) == 1)
    context.actions.click(button.bounds.center)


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
    is_list_hidden = any(control.role is Role.BUTTON for control in locators.named(PANEL))
    list_end = -math.inf if is_list_hidden else min(
        (right(control.bounds) for control in licenses if control.role is Role.BUTTON), default=math.inf)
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
    open_settings_page(context)
    _wait_for_category(context, "click the settings button", SETUP)
    _click(context, LICENSES)
    _wait_for_category(context, f"click {LICENSES!r}", LICENSES)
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


# The cases of the categories, the same on every target.
CATEGORY_CASES = (
    Case("The back and forward buttons go through the opened categories", buttons_go_through_the_categories),
    Case("The shortcut for back acts on the docked page in use", back_shortcut_acts_on_the_docked_page_in_use),
)
