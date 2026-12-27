from cases.browser import Browser
from cases.case import Case
from cases.case_context import CaseContext
from cases.date_cases import FORMAT_LABEL, ORDER_LABEL, WARNING, type_bad_format
from cases.geometry import grown, intersection, lies_in, overlaps
from cases.new_tab_page import SETTINGS_PAGE
from cases.settings_page import open_settings_page, scroll_to_dropdown, scroll_to_text_box, shows_whole
from cases.shown_message import WHOLE_MESSAGE, read_message
from cases.target_profile import TargetProfile
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure

# The name of the case.
WARNING_CASE_NAME = "Resting the pointer on a warning shows its whole message"

# The most pixels between the icon of a warning and its message.
NEAR = 16

# The most pixels between an edge of the message at the first look and the same edge at a later one. Chrome on Windows
# can move one edge by a row of pixels while the pointer rests.
EDGE_MOVE = 1

# How many pixels around the message the later looks reach, so that they still find one that moved.
REACH = 8

# The step in which the pointer rests on the icon.
REST = "rest the pointer on the icon of the warning"


# The user types a date format that is not good on Setup and rests the pointer on the icon of its warning. The whole
# message comes up beside the icon and stays while the pointer rests, with each edge at most EDGE_MOVE from its first
# place. It lies above the page and can reach over its end, so the case looks at the whole content of the window.
def resting_on_a_warning_shows_its_message(context: CaseContext) -> None:
    open_settings_page(context)
    scroll_to_dropdown(context, ORDER_LABEL)
    type_bad_format(context)
    scroll_to_text_box(context, FORMAT_LABEL)
    locators = context.locators()
    icon = _whole_icon(context, locators.page_area(SETTINGS_PAGE))
    window = locators.window_area()
    before = context.picture(REST, window)
    context.actions.move(icon.center)
    message = context.wait(REST, f"{WHOLE_MESSAGE}, beside the icon at {icon}",
        lambda: read_message(REST, before, context.picture(REST, window)),
        lambda message: overlaps(grown(message, NEAR), icon))
    around = intersection(grown(message, REACH), before.area)
    context.hold(REST, f"the message at {message}, no edge more than {EDGE_MOVE} pixel away",
        lambda: read_message(REST, before.cut(around), context.picture(REST, around)),
        lambda now: lies_in(now, message, EDGE_MOVE) and lies_in(message, now, EDGE_MOVE))


# The place of the icon of the warning about the date format. Fails the step unless a user sees the whole icon.
def _whole_icon(context: CaseContext, page: Rectangle) -> Rectangle:
    icons = [button.bounds for button in context.locators().buttons(WARNING)]

    if len(icons) != 1 or not shows_whole(page, icons[0]):
        raise StepFailure(REST, f"one whole icon inside {page}", f"{icons}")

    return icons[0]


# The case of the warnings on the target. Safari has none, because it draws no page on the Macs of GitHub, so that no
# picture shows the message there, see #702. A live test of the desktop app runs the steps of the case too.
def warning_cases(profile: TargetProfile) -> tuple[Case, ...]:
    if profile.browser is Browser.SAFARI:
        return ()

    return (Case(WARNING_CASE_NAME, resting_on_a_warning_shows_its_message),)
