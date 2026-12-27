from cases.case_context import CaseContext
from cases.geometry import bottom, right
from cases.new_tab_page import SETTINGS_PAGE
from driver.control import Control
from driver.point import Point
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure

# How far left of a dropdown the wheel turns. The page is empty there, so the wheel turns over no other control.
WHEEL_DISTANCE = 16

# The step of open_settings_page.
CLICK_SETTINGS_BUTTON = "click the settings button"


# Clicks the settings button, which shows the Settings page, with Setup as its first category.
def open_settings_page(context: CaseContext) -> None:
    locators = context.locators()
    _, settings_button = locators.strip_end(locators.first_row())
    context.actions.click(settings_button.bounds.center)


# Turns the wheel over the Settings page, which opens at its start, until a user sees the whole dropdown with the label,
# and returns the dropdown at its place at rest. Fails the step with that place when the page cannot show it: when it
# lies above the part that shows, or when the wheel no longer moves it up.
def scroll_to_dropdown(context: CaseContext, label: str) -> Control:
    step = f"scroll to the dropdown {label!r}"

    # The dropdown and the part of the page that shows, as they are now.
    def read() -> tuple[Control, Rectangle]:
        locators = context.locators()
        return locators.dropdown(label), locators.page_area(SETTINGS_PAGE)

    # Both once two reads in a row are the same.
    def read_at_rest() -> tuple[Control, Rectangle]:
        return context.wait(step, "the page at rest", lambda: (read(), read()), lambda reads: reads[0] == reads[1])[1]

    dropdown, page = read_at_rest()

    while not _shows_whole(page, dropdown.bounds):
        place = dropdown.bounds
        expected = f"the whole dropdown inside {page}"

        if place.top <= page.top:
            raise StepFailure(step, expected, f"{place}")

        context.actions.turn_wheel(Point(place.left - WHEEL_DISTANCE, page.center.top), 1)
        context.wait(step, f"{expected}, or further up than before", lambda: read()[0].bounds,
            lambda bounds: bounds.top < place.top)
        dropdown, page = read_at_rest()

    return dropdown


# Whether the control lies on the part of the page that shows, clear of its upper and its lower edge, because a system
# can report a control that the edge cuts as lower than it is.
def _shows_whole(page: Rectangle, control: Rectangle) -> bool:
    return (page.left <= control.left and right(control) <= right(page) and page.top < control.top
        and bottom(control) < bottom(page))
