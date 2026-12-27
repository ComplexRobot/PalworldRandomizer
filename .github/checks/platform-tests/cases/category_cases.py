import math
from collections.abc import Callable

from cases.case import Case
from cases.case_context import CaseContext
from cases.geometry import right
from cases.language_cases import LANGUAGE_LABEL
from cases.panel_page import buttons_named
from cases.settings_page import open_settings_page
from driver.role import Role

# The two categories of the Settings page.
SETUP = "Setup"
LICENSES = "Licenses"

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
# that name, which lies at the right of the button of that name in the list.
def _shown_categories(context: CaseContext) -> list[str]:
    locators = context.locators()
    licenses = locators.named(LICENSES)
    list_end = min((right(control.bounds) for control in licenses if control.role is Role.BUTTON), default=math.inf)
    is_shown = {
        SETUP: any(control.role is Role.COMBO_BOX for control in locators.named(LANGUAGE_LABEL)),
        LICENSES: any(control.bounds.left >= list_end for control in licenses),
    }
    return [category for category, shown in is_shown.items() if shown]


# The case of the categories, the same on every target.
CATEGORY_CASES = (
    Case("The back and forward buttons go through the opened categories", buttons_go_through_the_categories),
)
