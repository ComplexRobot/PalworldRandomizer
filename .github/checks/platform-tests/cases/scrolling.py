from collections.abc import Callable

from cases.case_context import CaseContext
from cases.geometry import bottom, right
from cases.locators import Locators
from cases.new_tab_page import SETTINGS_PAGE
from driver.control import Control
from driver.point import Point
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure

# How far left of a control the wheel turns. The page is empty there, so the wheel turns over no other control.
WHEEL_DISTANCE = 16


# Scrolls to the dropdown with the label, as scroll_to does.
def scroll_to_dropdown(context: CaseContext, label: str) -> Control:
    return scroll_to(context, "dropdown", label, lambda locators: locators.dropdown(label))


# Scrolls to the button with the name, as scroll_to does.
def scroll_to_button(context: CaseContext, name: str, title: str = SETTINGS_PAGE) -> Control:
    return scroll_to(context, "button", name, lambda locators: locators.button(name), title=title)


# Scrolls to the text box with the label, as scroll_to does.
def scroll_to_text_box(context: CaseContext, label: str) -> Control:
    return scroll_to(context, "text box", label, lambda locators: locators.text_box(label))


# Scrolls to the text box with the label as scroll_to_text_box does, but also up to one that lies above the part of the
# page that shows, as after another control was scrolled to.
def scroll_back_to_text_box(context: CaseContext, label: str) -> Control:
    return scroll_to(context, "text box", label, lambda locators: locators.text_box(label), can_go_up=True)


# Turns the wheel over the page with the title, which opens at its start, until a user sees the whole control of the
# kind with the label, and returns the control at its place at rest. Fails the step with that place when the page cannot
# show it: when it lies above the part that shows and the wheel cannot go up, when a turn moved it past that part, or
# when the wheel no longer moves it.
def scroll_to(context: CaseContext, kind: str, label: str, find: Callable[[Locators], Control],
    can_go_up: bool = False, title: str = SETTINGS_PAGE) -> Control:
    step = f"scroll to the {kind} {label!r}"

    # The control and the part of the page that shows, as they are now.
    def read() -> tuple[Control, Rectangle]:
        locators = context.locators()
        return find(locators), locators.page_area(title)

    # Both once they are at rest.
    def read_at_rest() -> tuple[Control, Rectangle]:
        return context.wait_at_rest(step, "the page at rest", read, lambda _: True)

    control, page = read_at_rest()
    goes_up = can_go_up and control.bounds.top <= page.top
    notches, way = (-1, "down") if goes_up else (1, "up")

    while not shows_whole(page, control.bounds):
        place = control.bounds
        expected = f"the whole {kind} inside {page}"

        if (place.top <= page.top) != goes_up:
            raise StepFailure(step, expected, f"{place}")

        context.actions.turn_wheel(Point(place.left - WHEEL_DISTANCE, page.center.top), notches)
        context.wait(step, f"{expected}, or further {way} than before", lambda: read()[0].bounds,
            lambda bounds: bounds.top > place.top if goes_up else bounds.top < place.top)
        control, page = read_at_rest()

    return control


# Whether the control lies on the part of the page that shows, clear of its upper and its lower edge, because a system
# can report a control that the edge cuts as lower than it is.
def shows_whole(page: Rectangle, control: Rectangle) -> bool:
    return (page.left <= control.left and right(control) <= right(page) and page.top < control.top
        and bottom(control) < bottom(page))
