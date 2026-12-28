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

# The step of open_settings_page.
CLICK_SETTINGS_BUTTON = "click the settings button"


# Clicks the settings button, which shows the Settings page, with Setup as its first category.
def open_settings_page(context: CaseContext) -> None:
    context.actions.click(context.locators().settings_button().bounds.center)


# Requires that the step left the dropdown with the label showing the choice.
def wait_for_dropdown(context: CaseContext, step: str, label: str, choice: str) -> None:
    context.wait(step, f"the dropdown {label!r} with {choice!r}", lambda: context.locators().dropdown(label).value,
        lambda value: value == choice)


# Scrolls to the dropdown with the label, as _scroll_to does.
def scroll_to_dropdown(context: CaseContext, label: str) -> Control:
    return _scroll_to(context, "dropdown", label, lambda locators: locators.dropdown(label))


# Scrolls to the button with the name, as _scroll_to does.
def scroll_to_button(context: CaseContext, name: str) -> Control:
    return _scroll_to(context, "button", name, lambda locators: locators.button(name))


# Scrolls to the text box with the label, as _scroll_to does.
def scroll_to_text_box(context: CaseContext, label: str) -> Control:
    return _scroll_to(context, "text box", label, lambda locators: locators.text_box(label))


# Scrolls to the text box with the label as scroll_to_text_box does, but also up to one that lies above the part of the
# page that shows, as after another control was scrolled to.
def scroll_back_to_text_box(context: CaseContext, label: str) -> Control:
    return _scroll_to(context, "text box", label, lambda locators: locators.text_box(label), can_go_up=True)


# Scrolls to the number box with the label on the page with the title, as _scroll_to does.
def scroll_to_number_box(context: CaseContext, label: str, title: str) -> Control:
    return _scroll_to(context, "number box", label, lambda locators: locators.number_box(label), title=title)


# Scrolls to the switch with the label on the page with the title, as _scroll_to does.
def scroll_to_switch(context: CaseContext, label: str, title: str) -> Control:
    return _scroll_to(context, "switch", label, lambda locators: locators.switch(label), title=title)


# Turns the wheel over the page with the title, which opens at its start, until a user sees the whole control of the
# kind with the label, and returns the control at its place at rest. Fails the step with that place when the page cannot
# show it: when it lies above the part that shows and the wheel cannot go up, when a turn moved it past that part, or
# when the wheel no longer moves it.
def _scroll_to(context: CaseContext, kind: str, label: str, find: Callable[[Locators], Control],
    can_go_up: bool = False, title: str = SETTINGS_PAGE) -> Control:
    step = f"scroll to the {kind} {label!r}"

    # The control and the part of the page that shows, as they are now.
    def read() -> tuple[Control, Rectangle]:
        locators = context.locators()
        return find(locators), locators.page_area(title)

    # Both once two reads in a row are the same.
    def read_at_rest() -> tuple[Control, Rectangle]:
        return context.wait(step, "the page at rest", lambda: (read(), read()), lambda reads: reads[0] == reads[1])[1]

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
